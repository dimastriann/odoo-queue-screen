{
    "name": "Queue Screen - Point of Sale",
    "summary": "Configure queue channels for Point of Sale",
    "version": "19.0.1.0.0",
    "category": "Sales/Point of Sale",
    "license": "LGPL-3",
    "depends": ["dn_queue_screen", "point_of_sale"],
    "data": [
        "security/queue_screen_pos_security.xml",
        "views/pos_config_views.xml",
    ],
    "application": False,
    "installable": True,
}
