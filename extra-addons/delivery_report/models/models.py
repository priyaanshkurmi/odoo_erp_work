# -*- coding: utf-8 -*-

import logging
from odoo import models, fields, api

_logger = logging.getLogger(__name__)

class DeliveryOrder(models.Model):
    _inherit = "stock.picking"

    barcode_value = fields.Char("Barcode Value", compute="_compute_barcode_value")

    def _compute_barcode_value(self):
        for picking in self:
            # Short token instead of long URL
            picking.barcode_value = f"PICK-{picking.id}"

    def get_report_moves(self):
        """Get moves for the delivery report, showing only the main products from sale order"""
        self.ensure_one()
        _logger.info(f"\n{'='*50}\nStarting delivery report move selection\n{'='*50}")

        if not self.sale_id:
            _logger.info("No sale order found for this picking")
            return self.env['stock.move']

        _logger.info(f"Processing sale order: {self.sale_id.name}")
        
        # Create virtual moves for main products
        result = []
        
        for line in self.sale_id.order_line:
            _logger.info(f"""
                Processing sale order line:
                Product: {line.product_id.name}
                Product ID: {line.product_id.id}
                Ordered Quantity: {line.product_uom_qty}
                Unit of Measure: {line.product_uom.name}
                Sale Line ID: {line.id}
            """)

            # Create a virtual move for the main product
            virtual_move = self.env['stock.move'].new({
                'name': line.product_id.name,
                'product_id': line.product_id.id,
                'product_uom_qty': line.product_uom_qty,
                'product_uom': line.product_uom.id,
                'location_id': self.location_id.id,
                'location_dest_id': self.location_dest_id.id,
                'picking_id': self.id,
                'sale_line_id': line.id,
            })

            _logger.info(f"""
                Created virtual move for main product:
                Product: {virtual_move.product_id.name}
                Quantity: {virtual_move.product_uom_qty}
                UoM: {virtual_move.product_uom.name}
            """)

            result.append(virtual_move)

        _logger.info(f"""
            Final Results:
            Total moves selected: {len(result)}
            Products: {', '.join(m.product_id.name for m in result if m.product_id and m.product_id.name)}
        """)

        _logger.info(f"""
            Final Results:
            Total moves selected: {len(result)}
            Products: {', '.join(m.product_id.name for m in result if m.product_id and m.product_id.name)}
        """)

        return result