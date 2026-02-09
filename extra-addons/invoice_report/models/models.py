# -*- coding: utf-8 -*-
from odoo import models, fields, api
from num2words import num2words

class InvoiceReport(models.Model):
      _inherit = "account.move"

      amount_in_words = fields.Char(
        compute='amount_word',
        string='Amount ',
        readonly=True,
      )
     
      @api.depends('amount_residual')
      def amount_word(self):
         total_amount = self.amount_residual
         self.ensure_one()
         amount_in_words = num2words(int(total_amount))
         self.amount_in_words = amount_in_words[0].upper() + amount_in_words[1:]
         
      def get_sale_order_data(self):
         sale_line_ids = self.invoice_line_ids.mapped('sale_line_ids')
         if sale_line_ids:
            sale_order = sale_line_ids[0].order_id
            return sale_order
         return False
      
      @api.model
      def create(self, vals):
         # Call the super method to create the invoice
         new_record = super(InvoiceReport, self).create(vals)

         # Check if the created record is an invoice
         if new_record.move_type in ['out_invoice', 'in_invoice']:
            # Schedule an activity for the invoice
            activity_type = self.env.ref('mail.mail_activity_data_todo')
            date_deadline = fields.Date.today()
            summary = "Review New Invoice"
            note = "A new invoice has been created. Please review it."
            new_record.activity_schedule(
                activity_type_id=activity_type.id,
                date_deadline=date_deadline,
                summary=summary,
                note=note,
                user_id=new_record.user_id.id or self.env.uid
            )
         return new_record
