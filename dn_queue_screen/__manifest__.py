{
    "name": "Queue Screen Display",
    "summary": "Secure real-time queue operations and public displays",
    "description": """
        Manage independent service queues and show token-protected real-time
        public displays with reconnect recovery and operator isolation.
    """,
    "author": "dimastriann",
    "website": "https://github.com/dimastriann/odoo-queue-screen",
    "category": "Queue Screen",
    "version": "19.0.2.1.0",
    "license": "LGPL-3",
    "depends": ["bus"],
    "data": [
        "security/queue_screen_security.xml",
        "security/ir.model.access.csv",
        "views/queue_screen_public.xml",
        "views/queue_channel_views.xml",
        "views/queue_record_views.xml",
        "views/menuitems.xml",
    ],
    "assets": {
        "dn_queue_screen.assets_base": [
            ("include", "web._assets_helpers"),
            ("include", "web._assets_backend_helpers"),
            ("include", "web._assets_primary_variables"),
            "web/static/src/scss/pre_variables.scss",
            "web/static/lib/bootstrap/scss/_functions.scss",
            "web/static/lib/bootstrap/scss/_variables.scss",
            "web/static/lib/bootstrap/scss/_variables-dark.scss",
            "web/static/lib/bootstrap/scss/_maps.scss",
            ("include", "web._assets_bootstrap"),
            ("include", "web._assets_bootstrap_backend"),
            ("include", "web._assets_core"),
            ("remove", "web/static/src/core/browser/router.js"),
            ("remove", "web/static/src/core/debug/**/*"),
            "bus/static/src/services/bus_service.js",
            "bus/static/src/services/worker_service.js",
            "bus/static/src/bus_parameters_service.js",
            "bus/static/src/multi_tab_service.js",
            "bus/static/src/legacy_multi_tab_service.js",
            "bus/static/src/multi_tab_shared_worker_service.js",
            "bus/static/src/multi_tab_fallback_service.js",
            "bus/static/src/workers/*",
        ],
        "dn_queue_screen._assets_queue": [
            # 'web/static/src/scss/functions.scss',
            ("include", "dn_queue_screen.assets_base"),
            # Queue App Components
            "dn_queue_screen/static/src/queue/queue_app.js",
            "dn_queue_screen/static/src/queue/queue_state.js",
            "dn_queue_screen/static/src/queue/queue_screen.scss",
            "dn_queue_screen/static/src/queue/queue_app.xml",
        ],
        "dn_queue_screen.assets_queue_prod": [
            ("include", "dn_queue_screen._assets_queue"),
            # Start the main queue app
            "dn_queue_screen/static/src/queue/main.js",
        ],
        "web.assets_unit_tests": [
            "dn_queue_screen/static/src/queue/queue_state.js",
            "dn_queue_screen/static/tests/queue_state.test.js",
        ],
    },
    "application": True,
    "installable": True,
}
