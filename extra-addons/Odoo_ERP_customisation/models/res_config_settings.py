# -*- coding: utf-8 -*-

from odoo import api, fields, models


class Company(models.Model):
    _inherit = 'res.company'

    validation_limit = fields.Float(
        string="Discount Percentage Limit")
    buffer_hours = fields.Float(string="Buffer Hours")
    stock_check = fields.Selection([('on_hand_qty', 'Based on Hand Quantity'),
                                    ('forcasted_qty', 'Based on Forcasted Quantity')], string="Approval Based on")

class ResDiscountSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    validation_limit = fields.Float(
        string="Discount limit requires approval in %",
        related='company_id.validation_limit', readonly=False)
    
    buffer_hours = fields.Float(string="Buffer Hours",related="company_id.buffer_hours",readonly=False)
    stock_check = fields.Selection(
        related="company_id.stock_check", string="Approval Based on", readonly=False)
