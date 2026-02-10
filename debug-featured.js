// Script de diagnóstico para propiedades destacadas
// Ejecutar en la consola del navegador en https://inmobiliariarual.com/

async function debugFeatured() {
  console.log('=== DIAGNÓSTICO DE PROPIEDADES DESTACADAS ===\n');
  
  // 1. Verificar todas las propiedades
  console.log('1. Consultando TODAS las propiedades...');
  const allUrl = 'https://inmobiliariarual.com/wp/wp-json/rual/v1/propiedades?per_page=100';
  const allRes = await fetch(allUrl);
  const allData = await allRes.json();
  const allItems = allData.items || [];
  
  console.log(`   Total propiedades: ${allItems.length}`);
  console.log(`   Estructura de respuesta:`, Object.keys(allData));
  
  // 2. Filtrar destacadas
  const featured = allItems.filter(p => p.featured === true);
  console.log(`\n2. Propiedades con featured=true: ${featured.length}`);
  
  if (featured.length > 0) {
    console.log('   Propiedades destacadas encontradas:');
    featured.forEach(p => {
      console.log(`   - ${p.title}`);
      console.log(`     featured: ${p.featured} (tipo: ${typeof p.featured})`);
      console.log(`     id: ${p.id}`);
    });
  }
  
  // 3. Ver todas las variaciones del campo featured
  console.log(`\n3. Analizando campo 'featured' en todas las propiedades:`);
  const featuredValues = {};
  allItems.forEach(p => {
    const val = JSON.stringify(p.featured);
    featuredValues[val] = (featuredValues[val] || 0) + 1;
  });
  console.log('   Distribución de valores:');
  Object.entries(featuredValues).forEach(([val, count]) => {
    console.log(`   - ${val}: ${count} propiedades`);
  });
  
  // 4. Probar el endpoint con featured=1
  console.log(`\n4. Consultando endpoint con featured=1...`);
  const featUrl = 'https://inmobiliariarual.com/wp/wp-json/rual/v1/propiedades?featured=1&per_page=10';
  const featRes = await fetch(featUrl);
  const featData = await featRes.json();
  const featItems = featData.items || [];
  
  console.log(`   Propiedades retornadas: ${featItems.length}`);
  if (featItems.length > 0) {
    console.log('   Títulos:');
    featItems.forEach(p => console.log(`   - ${p.title}`));
  }
  
  // 5. Revisar primeras 5 propiedades completas
  console.log(`\n5. Datos completos de las primeras 3 propiedades:`);
  allItems.slice(0, 3).forEach((p, i) => {
    console.log(`\n   Propiedad ${i + 1}: ${p.title}`);
    console.log(`   featured: ${p.featured} (${typeof p.featured})`);
    console.log(`   id: ${p.id}`);
  });
  
  console.log('\n=== FIN DEL DIAGNÓSTICO ===');
  
  return {
    total: allItems.length,
    featured: featured.length,
    featuredEndpoint: featItems.length,
    featuredList: featured.map(p => ({ id: p.id, title: p.title, featured: p.featured }))
  };
}

// Ejecutar
debugFeatured().then(result => {
  console.log('\n📊 RESUMEN:');
  console.log(result);
});
