<?php
define( 'WP_CACHE', true );


/**
 * The base configuration for WordPress
 *
 * The wp-config.php creation script uses this file during the installation.
 * You don't have to use the web site, you can copy this file to "wp-config.php"
 * and fill in the values.
 *
 * This file contains the following configurations:
 *
 * * Database settings
 * * Secret keys
 * * Database table prefix
 * * Localized language
 * * ABSPATH
 *
 * @link https://wordpress.org/support/article/editing-wp-config-php/
 *
 * @package WordPress
 */

// ** Database settings - You can get this info from your web host ** //
/** The name of the database for WordPress */
define( 'DB_NAME', 'u690767796_QO2dX' );

/** Database username */
define( 'DB_USER', 'u690767796_kUauR' );

/** Database password */
define( 'DB_PASSWORD', 'jt80vjJAFr' );

/** Database hostname */
define( 'DB_HOST', '127.0.0.1' );

/** Database charset to use in creating database tables. */
define( 'DB_CHARSET', 'utf8' );

/** The database collate type. Don't change this if in doubt. */
define( 'DB_COLLATE', '' );

/**#@+
 * Authentication unique keys and salts.
 *
 * Change these to different unique phrases! You can generate these using
 * the {@link https://api.wordpress.org/secret-key/1.1/salt/ WordPress.org secret-key service}.
 *
 * You can change these at any point in time to invalidate all existing cookies.
 * This will force all users to have to log in again.
 *
 * @since 2.6.0
 */
define( 'AUTH_KEY',          '`rRz%v~_4P@7_ucCtZ}~:f8~V[%9f^l_Z@(d!Q97|h]X`wa*O1?ttQ<w?v*_Xqh}' );
define( 'SECURE_AUTH_KEY',   'Tp+]3[=}QfoYt1N2MdOOj{:Yr?2/(>,O#E,iqv~ORt Z.)CJ2e-X=&38aHL0w=~G' );
define( 'LOGGED_IN_KEY',     'k%?9F?Y+HAs=7%`vW3aobe$[]<vIYhhD7f9e}VEh%<0C mJZunwf@mPJ-wFnYY/~' );
define( 'NONCE_KEY',         'aPx8K#c;O!oAqYD3{q?_BkHuk9|,--B8w 9G.]!<9_/qU#sRML^[OE6]Z>`Q{v!m' );
define( 'AUTH_SALT',         'XDd.~r6Z`@Wl O|G X#M:*+_alH-#oddtO_D~7>I}iz[KplAsxDgT?)e^x-EX 3[' );
define( 'SECURE_AUTH_SALT',  '(MLOxh?r~^=xxhx=Z..@_.j(M~EmTRN{qQSV<Qnd8A.j,F3ZP|W%XNe{i7f*%GNh' );
define( 'LOGGED_IN_SALT',    'nh3pO]q]XKV!3M>)?M`lBCj(oUy;_G35U5<2Ws-(7x,{zUB`1@xTtsWA<P+0yFd$' );
define( 'NONCE_SALT',        'c^ihE?4h(H:#y6sYB8^:g$9axDNX1F<|aWXG^tILd&q(H%6zEM6|gw5:}2D1hM;O' );
define( 'WP_CACHE_KEY_SALT', '^m?R:r]YS8NPAGAE+w%@@gkz$>Cs{>^H$#L(v8#o+e}6MxYYlL(tV`Cght4Pkp~Q' );


/**#@-*/

/**
 * WordPress database table prefix.
 *
 * You can have multiple installations in one database if you give each
 * a unique prefix. Only numbers, letters, and underscores please!
 */
$table_prefix = 'wp_';


/* Add any custom values between this line and the "stop editing" line. */



/**
 * For developers: WordPress debugging mode.
 *
 * Change this to true to enable the display of notices during development.
 * It is strongly recommended that plugin and theme developers use WP_DEBUG
 * in their development environments.
 *
 * For information on other constants that can be used for debugging,
 * visit the documentation.
 *
 * @link https://wordpress.org/support/article/debugging-in-wordpress/
 */

define( 'WP_DEBUG', true );
define( 'WP_DEBUG_DISPLAY', true );

define( 'FS_METHOD', 'direct' );
define( 'COOKIEHASH', 'f431604ae63f8d31a47529499ecbdfd2' );
define( 'WP_AUTO_UPDATE_CORE', 'minor' );

define('WP_HOME', 'https://inmobiliariarual.com/wp');
define('WP_SITEURL', 'https://inmobiliariarual.com/wp');
/* That's all, stop editing! Happy publishing. */

/** Absolute path to the WordPress directory. */
if ( ! defined( 'ABSPATH' ) ) {
	define( 'ABSPATH', __DIR__ . '/' );
}

/** Sets up WordPress vars and included files. */
require_once ABSPATH . 'wp-settings.php';
