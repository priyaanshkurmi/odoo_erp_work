# -*- coding: utf-8 -*-

from odoo import models, fields, api

from num2words import num2words


class QuotationReport(models.Model):
     _inherit = "sale.order"

     amount_in_words = fields.Char(
        compute='amount_word',
        string='Amount ',
        readonly=True,
    )
     
     @api.depends('amount_total')
     def amount_word(self):
        total_amount = self.amount_total
        self.ensure_one()
        amount_in_words = num2words(int(total_amount))
        self.amount_in_words = amount_in_words[0].upper() + amount_in_words[1:]


class ResCompany(models.Model):
    _inherit = 'res.company'

    # Adding a boolean field to indicate if the logo is on the right side in reports
    is_logo_right_side = fields.Boolean(string='Logo on Right Side in Reports')
    is_tendril = fields.Boolean(string="Tendril")

    # Adding fields to store the bank details of the company
    bank_name = fields.Char(string="Bank Name")
    account_name = fields.Char(string="Account Name")
    account_number = fields.Char(string="Account Number")
    currency = fields.Char(string="Currency", default="UAE Dirhams (AED)" )
    swift_code = fields.Char(string="Swift Code")
    iban_number = fields.Char(string="IBAN Number")
