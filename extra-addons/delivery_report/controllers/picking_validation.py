# -*- coding: utf-8 -*-
from odoo import http

class PickingValidateController(http.Controller):

    @http.route('/scan/<string:token>', auth='public', type='http')
    def scan_validate_picking(self, token, **kw):
        """
        Example: /scan/PICK-47
        Barcode only encodes "PICK-47".
        Controller extracts the ID and validates automatically.
        """
        if not token.startswith("PICK-"):
            return "❌ Invalid token."

        try:
            picking_id = int(token.replace("PICK-", ""))
        except ValueError:
            return "❌ Invalid picking ID."

        picking = http.request.env['stock.picking'].sudo().browse(picking_id)
        if not picking.exists():
            return "❌ Picking not found."

        if picking.state not in ["assigned", "confirmed"]:
            return f"⚠️ Picking {picking.name} is in state {picking.state}, cannot validate."

        try:
            picking.button_validate()
            return f"✅ Picking {picking.name} validated successfully!"
        except Exception as e:
            return f"⚠️ Could not validate: {str(e)}"