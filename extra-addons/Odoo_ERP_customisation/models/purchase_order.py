# -*- coding: utf-8 -*-

from odoo import fields, models, api, _
from odoo.exceptions import UserError, ValidationError
from datetime import timedelta

class PurchaseOrder(models.Model):
    _inherit = 'purchase.order'

    start_time = fields.Datetime(
        string='Event Start Date',
        tracking=True, 
        required=False,
    )
    end_time = fields.Datetime(
        string='Event End Date',
        tracking=True, 
        required=False,
    )
    is_cross_hire = fields.Boolean(string='Is Cross Hire')

    @api.constrains('start_time', 'end_time', 'is_cross_hire')
    def _check_event_dates(self):
        for order in self:
            if order.is_cross_hire:
                if not order.start_time:
                    raise ValidationError(_("Event Start Date is required for cross-hire orders"))
                if not order.end_time:
                    raise ValidationError(_("Event End Date is required for cross-hire orders"))
                if order.start_time > order.end_time:
                    raise ValidationError(_("Event End Date must be after Start Date"))

    def button_confirm(self):
        res = super(PurchaseOrder, self).button_confirm()
        
        # Only create stock picking for cross-hire orders
        if not self.is_cross_hire:
            return res
            
        # Validate dates for cross-hire orders
        if not self.end_time:
            raise UserError(_("Event End Date is required for cross-hire operations"))
            
        customer_location = self.env.ref('stock.stock_location_customers')
        stock_location = self.env['stock.warehouse'].search(
            [('company_id', '=', self.company_id.id)], limit=1).lot_stock_id
        
        move_ids = []
        for line in self.order_line:
            if line.product_id.detailed_type == 'product':
                move_vals = {
                    'name': 'In x %s' % line.product_id.name,
                    'product_id': line.product_id.id,
                    'location_id': stock_location.id,
                    'location_dest_id': customer_location.id,
                    'product_uom_qty': line.product_uom_qty,
                    'product_uom': line.product_id.uom_id.id,
                    'purchase_line_id': line.id
                }
                move_ids.append((0, 0, move_vals))
        
        picking_type = self.env['stock.picking.type'].search([
            ('warehouse_id', '=', self.picking_type_id.warehouse_id.id),
            ('code', '=', 'outgoing'),
            ('company_id', '=', self.company_id.id)
        ])
        
        picking = self.env['stock.picking'].create({
            'origin': self.name,
            'partner_id': self.partner_id.id,
            'picking_type_id': picking_type.id,
            'location_id': stock_location.id,
            'location_dest_id': customer_location.id,
            'move_ids': move_ids,
            'state': 'draft',
            'scheduled_date': self.end_time.date()
        })
        
        picking.action_confirm()
        return res