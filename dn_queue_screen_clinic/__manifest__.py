{
    "name": "Queue Screen - Clinic",
    "summary": "Configure clinic service points for queue channels",
    "version": "19.0.2.0.0",
    "category": "Services",
    "author": "dimastriann",
    "website": "https://github.com/dimastriann/odoo-queue-screen",
    "license": "LGPL-3",
    "depends": ["dn_queue_screen", "contacts"],
    "data": [
        "security/queue_screen_clinic_security.xml",
        "security/ir.model.access.csv",
        "views/clinic_service_point_views.xml",
        "views/clinic_checkin_views.xml",
        "views/menuitems.xml",
    ],
    "application": False,
    "installable": True,
}
