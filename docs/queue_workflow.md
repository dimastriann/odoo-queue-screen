# Queue Screen Workflow

## Purpose

`dn_queue_screen` provides a reusable queue display for general service desks,
clinics, hospitals, and other organizations. A queue channel represents one
independent service flow and one public display endpoint.

Each channel owns an independent, concurrency-safe number sequence. The server
assigns the next number when an operator creates an entry. Administrators may
provide numbers during controlled data imports; doing so advances the sequence
past the imported number. Ordinary operators cannot choose or replace queue
numbers.

Responsible operators can use **Call Next** on a channel to call its oldest
waiting entry. The server locks the selected entry while claiming it, so two
operators cannot call the same customer concurrently. Calls never cross channel
or company boundaries, and the operator receives a clear message when no entry
is waiting.

## Canonical architecture

The supported display is the OWL application in
`dn_queue_screen/static/src/queue`. It receives its initial state from the
screen controller and subsequent changes from Odoo's bus service.

The server is the source of truth. Browser state is only a projection of queue
records stored by Odoo. Refreshing or reconnecting a screen must restore the
same current and recent queue state.

The older server-rendered prototype is not part of the supported architecture.
Only the token-protected OWL display route is used in production.

## Queue lifecycle

Each queue record belongs to exactly one channel and follows these transitions:

```text
in_queue -> on_call -> done
    |          |  \
    |          |   -> cancel
    |          -> skip -> on_call
    -> cancel
```

- `in_queue`: Waiting to be served.
- `on_call`: Currently being called at a room or counter. Calling an already
  called record is a recall and keeps the same state.
- `skip`: Temporarily moved out of the active call. It may be called again.
- `done`: Service was completed. This is a terminal state.
- `cancel`: The queue entry was cancelled. This is a terminal state.

Invalid transitions must be rejected by the server rather than relying on
button visibility in the browser.

## Display behavior

- **Now serving** shows the most recently called queue record.
- **Recent calls** shows a bounded, newest-first history configured by the
  channel.
- A call or recall moves the record to the front and triggers the configured
  visual/audio announcement.
- A skipped, completed, or cancelled record is removed from Now Serving when it
  is the active record.
- A reset clears the channel's active and recent display state.
- A newly opened or reconnected display loads its initial state from Odoo
  before processing live events.

## Room and counter terminology

The data model uses a numeric service location while display labels are channel
configuration. This allows the same value to be presented as `Room`, `Counter`,
`Desk`, `Clinic`, or another organization-specific term without changing queue
logic.

## Access model

Operators use authenticated Odoo views and are restricted by company and
channel responsibility rules. Administrators can configure all channels in
their allowed companies. A display uses a channel-specific, revocable access
token. Possession of a display token grants read-only access to that channel's
display data; it never grants record-management access.

Tokens must not be logged, exposed in unrelated responses, or accepted for an
inactive or inaccessible channel.

## Testing policy

The automated suite covers model transitions and validation, operator and
multi-company isolation, tokenized controller access, initial and reconnected
screen state, and real-time payload handling.
