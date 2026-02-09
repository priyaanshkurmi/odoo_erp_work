# -*- coding: utf-8 -*-

from odoo import models

class RentalAdvPAyment(models.TransientModel):
    _inherit = 'sale.advance.payment.inv'

    def create_invoices(self):
        res = super(RentalAdvPAyment,self).create_invoices()
        sale_order = self.env['sale.order'].browse(self.env.context.get('active_id'))
        if sale_order:
            sale_order.action_rented()
        return res