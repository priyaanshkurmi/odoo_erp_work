# -*- coding: utf-8 -*-

from odoo import models,fields,api

class SaleOrderDiscounts(models.TransientModel):
    _inherit = 'sale.order.discount'

    discount_type = fields.Selection(selection='_get_new_selection')

    @api.model
    def _get_new_selection(self):
        selection = [
        ('sol_discount', "On All Order Lines"),
            ('so_discount', "Global Discount"),
        ]
        return selection