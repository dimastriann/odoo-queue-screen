# -*- coding: utf-8 -*-

{
    "name": "Queue Screen Display",
    "summary": "Short (1 phrase/line) summary of the module's purpose",
    "description": """Long description of module's purpose""",
    "author": "dimastriann",
    "website": "https://github.com/dimastriann",
    # Categories can be used to filter modules in modules listing
    # Check https://github.com/odoo/odoo/blob/15.0/odoo/addons/base/data/ir_module_category_data.xml
    # for the full list
    "category": "Queue Screen",
    "version": "18.0.1.0.0",
    "license": "LGPL-3",
    # any module necessary for this one to work correctly
    "depends": ["bus"],
    # always loaded
    "data": [
        'security/ir.model.access.csv',
        "views/views.xml",
        "views/queue_screen_index.xml",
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
            "bus/static/src/bus_parameters_service.js",
            "bus/static/src/multi_tab_service.js",
            "bus/static/src/workers/*",
        ],
        "dn_queue_screen._assets_queue": [
            # 'web/static/src/scss/functions.scss',
            ("include", "dn_queue_screen.assets_base"),
            # Queue App Components
            "dn_queue_screen/static/src/queue/queue_app.js",
            "dn_queue_screen/static/src/queue/queue_app.xml",
        ],
        "dn_queue_screen.assets_queue_prod": [
            ("include", "dn_queue_screen._assets_queue"),
            # Start the main queue app
            "dn_queue_screen/static/src/queue/main.js",
        ],
    },
    # only loaded in demonstration mode
    "demo": [
        "demo/demo.xml",
    ],
}
