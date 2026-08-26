# Clinic Queue Integration

## Purpose and scope

`dn_queue_screen_clinic` manages patient movement through registration,
consultation, laboratory, cashier, pharmacy, and other service-point queues. It
stores patient identity only in authenticated Odoo records while public screens
receive a queue ticket and optional room number.

This addon is a patient-flow tool. It is **not an electronic medical-record
(EMR) system** and does not store diagnoses, clinical notes, prescriptions,
medical observations, or treatment decisions. Use an appropriate healthcare
system for clinical records and regulatory requirements.

## Installation and roles

1. Install **Queue Screen Display** and **Queue Screen - Clinic**.
2. Assign **Queue Screen / Clinic Queue Administrator** to staff who configure
   clinic service points.
3. Assign **Queue Screen / Clinic Queue Operator** to registration and
   fulfillment staff.
4. Add every operator to the responsible users of each queue channel they are
   permitted to operate.

Clinic administrators inherit the standard Queue Screen Administrator role.
Clinic operators inherit the standard Queue Screen Operator role. All records
remain restricted by the user's allowed companies and assigned channels.

## Service-point configuration

1. Create one queue channel for every independent public queue under **Queue
   Screen > Configuration > Queue Channels**.
2. Set the channel company, responsible operators, ticket prefix and padding,
   display settings, and room support where required.
3. Open **Queue Screen > Configuration > Clinic Service Points**.
4. Create departments or service points and link each one to a queue channel
   from the same company.

Examples include Registration, Consultation, Laboratory, Cashier, and Pharmacy.
Each channel maintains its own number sequence, so two service points may both
have a valid ticket such as `Q001`.

## Patient check-in

1. Open **Queue Screen > Operations > Patient Check-ins**.
2. Create a check-in and select an existing contact as the patient and one of
   the operator's assigned service points.
3. Odoo records the check-in time, starts an auditable clinic visit, and assigns
   the service point's next queue ticket on the server.

A patient cannot have two active check-ins at the same service point. The
duplicate decision is transaction-locked so simultaneous check-in terminals
cannot create duplicate active stages. After a stage is completed or cancelled,
a later independent check-in at that service point is allowed.

## Consultation workflow

Authenticated operators can assign a responsible practitioner/operator and a
consultation room, then use **Call / Recall**, **Skip**, **Complete**, or
**Cancel**. The assigned practitioner must be responsible for the service
point's queue channel and have access to its company.

Operators may update only the practitioner and room/routing fields. Patient,
company, service-point origin, queue entry, visit, and check-in time cannot be
rewritten after check-in.

## Multi-department routing

Complete the current queue stage, select **Route to Service Point**, and choose
**Route Patient**. Routing creates a new check-in and a new public queue record
for the destination. It never reuses the previous service point's ticket.

**Queue Screen > Operations > Patient Visits** shows the authenticated audit
chain, including every service point, ticket, timestamp, practitioner, room,
and state. Routing enforces these rules:

- only a completed stage can route the patient;
- a visit can have only one active queue stage;
- a visit cannot return to an earlier service point;
- the operator must be assigned to the destination channel; and
- routing cannot cross company boundaries.

## Optional Calendar appointments

Install **Queue Screen - Clinic Appointments**
(`dn_queue_screen_clinic_calendar`) to enable Calendar integration. This is a
separate addon so walk-in clinics do not need the `calendar` dependency.

On a Calendar event, select both **Clinic Patient** and **Clinic Service Point**.
The patient must also be an event attendee. Select **Clinic Check-in** to create
the standard patient check-in and queue ticket. An appointment can be checked
in only once, even after its queue stage becomes terminal. Walk-in check-ins
remain available without an appointment.

## Privacy and public displays

Public queue serialization is intentionally limited to:

- queue record ID and formatted ticket;
- numeric queue number;
- optional room or counter; and
- queue lifecycle state.

Patient names, contact IDs, visit IDs, appointment IDs, practitioners, and
check-in history are not included in public initial state or real-time bus
payloads. A public screen token grants read-only display access and never grants
access to authenticated clinic models.

Treat the public screen URL as a secret and revoke it if exposed. Configure
browser placement and physical screen visibility according to local healthcare
privacy requirements; this addon does not itself establish legal or regulatory
compliance.

## Operational limitations

- Patients are ordinary Odoo contacts; no clinical patient chart is created.
- Service-point routes are linear within one visit; returning to an earlier
  service point requires a new visit.
- Routing does not transfer diagnoses, documents, prescriptions, billing, or
  stock operations.
- Appointment integration uses Odoo Calendar attendees and is not a clinical
  scheduling or resource-capacity system.
- Queue records must not be repurposed to store patient names or medical data.

## Upgrade and verification

After deployment, upgrade `dn_queue_screen_clinic` and, when installed,
`dn_queue_screen_clinic_calendar`. Verify a walk-in from check-in through
completion and routing. For appointment deployments, also verify one expected
patient check-in and confirm that a second check-in is rejected.

Open the public screen during verification and confirm that it displays only
the queue ticket and configured service location, never patient identity.
