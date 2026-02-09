# -*- coding: utf-8 -*-

from odoo import models, fields
from odoo.exceptions import UserError


class CrossHire(models.TransientModel):
    _name = 'cross.hire'

    product_ids = fields.Many2many('product.product', string="Product")
    order_line_products = fields.Many2many(
        'product.product', relation='wa_product_order_line_rel',)
    partner_id = fields.Many2one("res.partner", string="Vendor")
    is_cross_hire = fields.Boolean()

    def create_purchase(self):
        active_so = self.env['sale.order'].browse(
            self.env.context.get('active_id'))
        if not self.partner_id:
            raise UserError("Please Select Vendor")
        if not self.product_ids:
            raise UserError("Please Select Products")
        purchase_vals = {
            'partner_id': self.partner_id.id,
            'start_time': active_so.start_time,
            'end_time': active_so.end_time,
            'date_order': active_so.start_time,
            'origin': active_so.name,
            'is_cross_hire': self.is_cross_hire
        }
        line_list = []
        for product in self.product_ids:
            line_vals = {
                'product_id': product.id,
                'product_qty':  sum(active_so.order_line.filtered(lambda x: x.product_id.id == product.id).mapped('product_uom_qty')),
            }
            line_list.append((0, 0, line_vals))
        purchase_vals['order_line'] = line_list
        created_po = self.env['purchase.order'].create(purchase_vals)
        return {
            'name': 'Purchase Order',
            'view_mode': 'form',
            'views': [(False, 'form')],
            'res_model': 'purchase.order',
            'type': 'ir.actions.act_window',
            'res_id': created_po.id,
        }
