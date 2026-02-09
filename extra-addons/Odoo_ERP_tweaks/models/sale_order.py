from odoo import models, api
from odoo.exceptions import UserError

class SaleOrder(models.Model):
    _inherit = 'sale.order'

    def action_merge_quotations(self):
        """
        Merges selected quotations into the first one in the recordset.
        - Validates that all selected records are actual quotations.
        - Copies order lines from other quotations.
        - Cancels the other quotations.
        """
        # NEW: Check if any of the selected records are not in a mergeable state
        for record in self:
            if record.state not in ['draft', 'sent']:
                raise UserError("Only draft or sent quotations can be merged. Please ensure you have not selected any confirmed Sales Orders.")

        if len(self) < 2:
            raise UserError("Please select at least two quotations to merge.")

        main_quotation = self[0]
        quotations_to_merge = self[1:]

        partner = main_quotation.partner_id
        if any(q.partner_id != partner for q in quotations_to_merge):
            raise UserError("All selected quotations must belong to the same customer.")

        for quotation in quotations_to_merge:
            for line in quotation.order_line:
                line.copy(default={'order_id': main_quotation.id})
            
            quotation.action_cancel()

        main_quotation.message_post(
            body=f"This quotation has been merged with: {', '.join(quotations_to_merge.mapped('name'))}."
        )

        return {
            'type': 'ir.actions.act_window',
            'res_model': 'sale.order',
            'res_id': main_quotation.id,
            'view_mode': 'form',
            'target': 'current',
        }