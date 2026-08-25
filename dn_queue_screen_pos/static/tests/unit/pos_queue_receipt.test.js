import { expect, test } from "@odoo/hoot";
import { queryOne } from "@odoo/hoot-dom";
import { ReceiptScreen } from "@point_of_sale/app/screens/receipt_screen/receipt_screen";
import { definePosModels } from "@point_of_sale/../tests/unit/data/generate_model_definitions";
import { getFilledOrder, setupPosEnv } from "@point_of_sale/../tests/unit/utils";
import { mountWithCleanup } from "@web/../tests/web_test_helpers";

definePosModels();

test("queue number is shown after payment and on the receipt", async () => {
    const store = await setupPosEnv();
    const order = await getFilledOrder(store);
    order.queue_name = "Q042";

    await mountWithCleanup(ReceiptScreen, {
        props: { orderUuid: order.uuid },
    });

    expect(queryOne(".o_pos_queue_confirmation").textContent).toContain("Q042");
    expect(queryOne(".o_pos_queue_receipt").textContent).toContain("Q042");
});
