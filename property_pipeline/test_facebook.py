"""
Script de prueba del scraper de Facebook.
Uso: .venv/bin/python test_facebook.py <URL>
"""
import asyncio, sys, re
from playwright.async_api import async_playwright

# Líneas de UI que no son contenido del post
UI_NOISE = [
    "Iniciar sesión", "¿Olvidaste la cuenta?", "Crear cuenta nueva",
    "Log in", "Sign up", "Publicación de ", "Asesoría inmobiliaria RUAL",
    "Me gusta", "Comentar", "Compartir", "Ver más", "Ver menos",
    "Todas las reacciones:", "veces compartido", "· ",
]
MESES = r"(enero|febrero|marzo|abril|mayo|junio|julio|agosto|septiembre|octubre|noviembre|diciembre)"


def clean_text(raw: str) -> str:
    lines = [l.strip() for l in raw.splitlines() if l.strip()]
    out, started = [], False
    for line in lines:
        # Saltar ruido de UI
        if any(line.startswith(n) or line == n for n in UI_NOISE):
            continue
        # Saltar líneas de fecha ("29 de enero", "15 de febrero a las...")
        if re.match(r"^\d{1,2} de " + MESES, line, re.I):
            continue
        # Saltar líneas solo con números (conteos de reacciones)
        if re.match(r"^\+?\d+$", line):
            continue
        # Parar en sección de comentarios
        if line in ("Me gusta", "Comentar", "Compartir"):
            break
        out.append(line)
        started = True
    return "\n".join(out).strip()


async def scrape(url: str):
    print(f"\n🔍 {url[:90]}\n")
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        ctx = await browser.new_context(
            user_agent="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36",
            locale="es-MX",
            viewport={"width": 1280, "height": 900},
        )
        page = await ctx.new_page()

        await page.route("**/*.{woff,woff2,ttf,mp4,webm}", lambda r: r.abort())

        print("  Cargando...")
        try:
            await page.goto(url, wait_until="domcontentloaded", timeout=30000)
        except Exception as e:
            print(f"  ⚠️  {e}")

        await page.wait_for_timeout(4000)
        # Scroll para lazy-load de imágenes visibles
        for pct in [0.3, 0.6, 1.0]:
            await page.evaluate(f"window.scrollTo(0, document.body.scrollHeight * {pct})")
            await page.wait_for_timeout(800)

        # Texto via innerText ANTES de navegar al visor (post original tiene el contenido)
        raw = await page.evaluate("document.body.innerText")
        text = clean_text(raw)

        # ── Navegar al visor de fotos para capturar TODAS las imágenes del carrusel ──
        # Buscar un enlace /photo/?fbid=...&set=pcb... que Facebook inyecta en las miniaturas
        photo_viewer_url = await page.evaluate("""
            () => {
                const anchors = Array.from(document.querySelectorAll('a[href*="/photo/"]'));
                const a = anchors.find(el => el.href.includes('set=pcb') || el.href.includes('fbid='));
                return a ? a.href : null;
            }
        """)

        def path_of(u): return u.split("?")[0]   # quitar tokens para deduplicar

        if photo_viewer_url:
            print(f"  📸 Visor encontrado → navegando al carrusel...")
            await page.goto(photo_viewer_url, wait_until="domcontentloaded", timeout=30000)
            await page.wait_for_timeout(3000)

            # Dar foco a la página
            await page.bring_to_front()
            await page.evaluate("window.focus()")

            # Click en la imagen grande para enfocar el visor
            try:
                await page.locator('img[src*="scontent"]').first.click(timeout=3000)
                await page.wait_for_timeout(600)
            except Exception:
                pass

            seen_in_carousel: set = set()
            dom_carousel: list = []
            loop_count = 0
            no_src = 0

            for step in range(150):
                # ── Navegar: 3 métodos en cascada ──
                # 1) Botón Next via aria-label (más fiable)
                nav_ok = await page.evaluate("""
                    () => {
                        const patterns = ['next', 'siguiente', 'forward', 'foto siguiente', 'next photo'];
                        for (const pat of patterns) {
                            const el = document.querySelector(`[aria-label*="${pat}" i]`);
                            if (el && el.offsetParent !== null) { el.click(); return true; }
                        }
                        return false;
                    }
                """)

                # 2) Despachar KeyboardEvent directamente en document (sin necesitar foco)
                if not nav_ok:
                    await page.evaluate("""
                        () => document.dispatchEvent(new KeyboardEvent('keydown', {
                            key: 'ArrowRight', code: 'ArrowRight',
                            keyCode: 39, which: 39, bubbles: true, cancelable: true
                        }))
                    """)

                # 3) Click en el botón derecho por posición (fallback visual)
                if not nav_ok:
                    await page.mouse.click(1150, 450)

                await page.wait_for_timeout(1800)

                # ── Extraer URL de la imagen visible ──
                src = await page.evaluate("""
                    () => {
                        // og:image es la más fiable en páginas de foto individual
                        const og = document.querySelector('meta[property="og:image"]');
                        if (og && og.content && og.content.includes('scontent')) return og.content;
                        // Fallback: img más grande del DOM
                        const imgs = Array.from(document.querySelectorAll('img[src*="scontent"]'))
                            .filter(i =>
                                i.src.includes('fbcdn') &&
                                !i.src.includes('s32x32') && !i.src.includes('s50x50') &&
                                !i.src.includes('s60x60') && !i.src.includes('p60x60') &&
                                i.offsetWidth > 200
                            );
                        if (!imgs.length) return null;
                        imgs.sort((a, b) => (b.offsetWidth * b.offsetHeight) - (a.offsetWidth * a.offsetHeight));
                        return imgs[0].src;
                    }
                """)

                if src:
                    no_src = 0
                    p = path_of(src)
                    if p in seen_in_carousel:
                        loop_count += 1
                        if loop_count >= 3:
                            print(f"     → loop detectado en paso {step + 1}")
                            break
                    else:
                        loop_count = 0
                        seen_in_carousel.add(p)
                        dom_carousel.append(src)
                else:
                    no_src += 1
                    if no_src >= 6:
                        break

            images = dom_carousel
            print(f"     → {len(images)} imágenes del carrusel")
        else:
            print("  ℹ️  Sin carrusel (post de una sola imagen)")
            images = []

        # Output
        print("═"*60)
        print("TEXTO LIMPIO:")
        print("─"*60)
        print(text[:1500] if text else "  ❌ Sin texto")
        print(f"\n{'─'*60}")
        print(f"IMÁGENES ({len(images)}):")
        print("─"*60)
        for i, img in enumerate(images[:8], 1):
            print(f"  {i}. ...{img[-70:]}")
        if not images:
            print("  ❌ Sin imágenes")
        print("\n" + "═"*60)
        print(f"✅ {len(text)} chars  |  {len(images)} imágenes")
        await browser.close()
        return text, images


if __name__ == "__main__":
    url = sys.argv[1] if len(sys.argv) > 1 else None
    if not url:
        print("Uso: .venv/bin/python test_facebook.py <URL_FACEBOOK>")
        sys.exit(1)
    asyncio.run(scrape(url))
