{
    "name": "Queue Screen - Clinic Appointments",
    "summary": "Check clinic appointments into service-point queues",
    "version": "19.0.1.0.0",
    "category": "Services",
    "author": "dimastriann",
    "website": "https://github.com/dimastriann/odoo-queue-screen",
    "license": "LGPL-3",
    "depends": ["dn_queue_screen_clinic", "calendar"],
    "data": [
        "views/calendar_event_views.xml",
        "views/clinic_checkin_views.xml",
    ],
    "application": False,
    "installable": True,
}
