# Point of Sale Queue Integration

## Purpose

`dn_queue_screen_pos` creates a collection queue ticket when an eligible Point
of Sale order is paid. The same ticket number is available on the POS payment
confirmation, printed receipt, POS order, and authenticated queue operation
views.

Queue creation is server-side and idempotent. Retrying synchronization or the
paid-order workflow cannot create a second ticket for the same POS order.

## Installation and access

1. Install **Queue Screen Display** and **Queue Screen - Point of Sale**.
2. Give configuration users **Point of Sale / Administrator** and **Queue
   Screen / Administrator** access.
3. Give fulfillment users **Queue Screen / POS Queue Operator** access and add
   them as responsible operators on the selected queue channel.

The POS Queue Operator role grants only the authenticated POS fulfillment
details required by queue staff. Existing company and channel-responsibility
record rules still apply.

## Configuration

1. Create a queue channel under **Queue Screen > Configuration > Queue
   Channels** and assign its responsible operators.
2. Open **Point of Sale > Configuration > Settings** and select the Point of
   Sale configuration to edit.
3. Enable **Queue Tickets** and select a queue channel from the same company.
4. Save the settings and reload any already-open POS session before taking new
   orders.

Each POS configuration targets one queue channel. Queue numbering, prefix,
padding, display history, colors, and public screen access remain configured on
that channel.

## Sales and fulfillment workflow

1. Complete payment for a positive-value sale in POS.
2. After the order is accepted by Odoo, its queue ticket appears on the payment
   confirmation and receipt.
3. In **Queue Screen > Operations > Queue Operations**, a POS queue operator
   can see the receipt reference, customer, and total for the linked ticket.
4. Set the **Collection Counter**, then use **Call**, **Skip**, **Recall**, and
   **Done** as in the standard queue lifecycle.

Cancelled draft orders and refund orders do not create collection tickets.
Completed tickets keep their normal queue history and POS link.

## Offline synchronization

The Odoo server assigns queue numbers, so an offline browser cannot reserve or
display a final queue ticket. When connectivity returns and the paid order is
synchronized, the server creates its ticket exactly once. Reprint the receipt
after successful synchronization if the customer needs the assigned number.

Do not use a browser-local order number as a substitute queue ticket: it does
not participate in the channel sequence and may collide with tickets created by
other terminals.

## Operational limitations

- Tickets are created only for paid, non-refund orders with a positive total.
- Existing orders are not backfilled when Queue Tickets is enabled later.
- One POS order can have only one queue ticket and one configured channel.
- The collection counter is assigned by an authenticated queue operator; POS
  payment does not select it automatically.
- Queue fulfillment does not change payment, stock, invoicing, or refund
  behavior in Point of Sale.

## Upgrade and verification

After deploying a newer revision, upgrade `dn_queue_screen_pos` so fields,
security roles, views, and frontend assets are refreshed. Then reload the POS
browser without using an old cached session and verify one paid test sale from
payment through queue completion.
