# -*- coding: utf-8 -*-

import base64
import logging
from odoo import api, models, fields
from odoo.exceptions import UserError
from odoo.tools.translate import _

_logger = logging.getLogger(__name__)


class AccountMove(models.Model):

    _inherit = "account.move"

    discount_total = fields.Monetary(
        compute="_compute_discount_total",
        string="Discount",
        currency_field="currency_id",
        store=True,
    )

    @api.depends("line_ids")
    def _compute_discount_total(self):
        for order in self:
            discount_total = 0.0
            source_order = self.line_ids.sale_line_ids.order_id
            if source_order:
                discount_total = source_order[0].discount_total
            order.update(
                {
                    "discount_total": discount_total,
                }
            )

    def _get_invoice_recipients(self):
        """Get all recipients for invoice email including:
        1. Customer contact (contact_person)
        2. Currently logged-in ERP user
        3. All admin users (excluding system user)
        """
        recipients = set()  # Using set instead of list to automatically handle duplicates
        
        # 1. Contact person from the sales order
        if self.invoice_origin:
            sale_order = self.env['sale.order'].search([('name', '=', self.invoice_origin)], limit=1)
            if sale_order and sale_order.contact_person and sale_order.contact_person.email:
                recipients.add(str(sale_order.contact_person.email).strip().lower())
        
        # 2. Current user (excluding system user)
        if self.env.user.email and self.env.user.id != 1:  # Remove the extra 'if' typo
            recipients.add(str(self.env.user.email).strip().lower())
        
        # 3. Admin users (excluding system user and current user if already added)
        admin_group = self.env.ref('base.group_system')
        admin_users = self.env['res.users'].search([('groups_id', 'in', [admin_group.id])])
        for user in admin_users:
            if user.email and user.id != 1:  # Skip system user (ID 1)
                email = str(user.email).strip().lower()
                recipients.add(email)  # No need for additional check as we're using set()
        
        return list(recipients)  # Convert back to list for compatibility

    def _send_draft_invoice_email(self):
        """Send email with PDF attachment for draft invoices"""
        self.ensure_one()
        try:
            # Get report by direct reference to template
            try:
                # Try to get invoice report directly
                report = self.env['ir.actions.report'].sudo()
                # Try standard invoice report first
                pdf_content, _ = report._render_qweb_pdf(
                    report_ref='account.report_invoice',
                    res_ids=[self.id]
                )
            except Exception as report_error:
                _logger.warning("Failed to generate invoice PDF with primary template: %s", str(report_error))
                try:
                    # Fallback to invoice with payments report
                    pdf_content, _ = report._render_qweb_pdf(
                        report_ref='account.report_invoice_with_payments',
                        res_ids=[self.id]
                    )
                except Exception as fallback_error:
                    _logger.error("Failed to generate invoice PDF with fallback template: %s", str(fallback_error))
                    raise UserError("Could not generate invoice PDF. Please check if invoice templates are properly installed.")

            report_name = f'Invoice_{self.name or "Draft"}.pdf'

            # Create attachment
            attachment = self.env['ir.attachment'].create({
                'name': report_name,
                'type': 'binary',
                'datas': base64.b64encode(pdf_content),
                'res_model': self._name,
                'res_id': self.id,
                'mimetype': 'application/pdf'
            })

            # Get email template
            email_template = self.env.ref('account.email_template_edi_invoice', raise_if_not_found=False)
            if not email_template:
                raise UserError("Email template not found")

            # Process recipients
            recipients = self._get_invoice_recipients()
            if not recipients:
                _logger.warning("No valid recipients found for invoice %s", self.name or '/')
                return False

            # Send email with attachment
            email_values = {
                #'attachment_ids': [(4, attachment.id)],
                'email_to': ','.join(recipients)  # Join recipients as comma-separated string
            }

            email_template.with_context(
                custom_layout="mail.mail_notification_light"
            ).send_mail(
                self.id,
                force_send=True,
                email_values=email_values
            )
            
            
            return True

        except Exception as e:
            _logger.error("Failed to send invoice email for %s: %s", self.name or '/', str(e))
            raise UserError("Failed to send invoice email. Error: %s" % str(e))

    @api.model_create_multi
    def create(self, vals_list):
        try:
            records = super().create(vals_list)
            
            # Only proceed with notifications and emails if records were actually created
            if records and all(r.id for r in records):
                for invoice in records:
                    # For customer invoices, verify all required conditions before sending email
                    if invoice.move_type == 'out_invoice' and invoice.invoice_origin:
                        # Get the related sale order and verify PO details
                        sale_order = self.env['sale.order'].search([('name', '=', invoice.invoice_origin)], limit=1)
                        if sale_order and sale_order.po_number and sale_order.po_date:
                            try:
                                invoice._send_draft_invoice_email()
                            except Exception as e:
                                _logger.error("Failed to send invoice email: %s", str(e))
                                # Don't raise the error to user, just log it
                        
                    # For vendor bills, create notifications
                    elif invoice.move_type == 'in_invoice':
                        account_manager = self.env.ref("account.group_account_manager").users
                        for user in account_manager:
                            self.env['user.push.notification'].create_user_notification(
                                user=user, 
                                name="Invoice Created", 
                                description=f"New Invoice {invoice.name} Created", 
                                res_model="account.move", 
                                res_id=invoice.id)
            
            return records
        except Exception as e:
            _logger.error("Failed during invoice creation: %s", str(e))
            raise

    def action_print_invoice_report(self):
        return self.env.ref('invoice_report.action_invoice_report').report_action(self)

class AccountMoveLine(models.Model):
    _inherit = 'account.move.line'

    prorated_tax = fields.Monetary(
        compute='_compute_prorated_tax',
        string='Prorated Tax',
        store=True,
        precompute=True,
    )

    @api.depends("move_id.discount_total")
    def _compute_prorated_tax(self):
        invoice = self.move_id
        discount_product_id = self.env.company.sale_discount_product_id.id
        discount_line = invoice.invoice_line_ids.filtered(
            lambda l: l.product_id.id == discount_product_id)

        # Total tax reduction from the discount line
        total_tax_reduction = abs(
            sum(line.l10n_ae_vat_amount for line in discount_line))

        # Sum of all taxes excluding the discount line
        total_tax_before_discount = abs(sum(
            line.l10n_ae_vat_amount for line in invoice.invoice_line_ids if line.product_id.id != discount_product_id))

        for line in invoice.invoice_line_ids:
            if line.product_id.id != discount_product_id and total_tax_before_discount:
                prorated_reduction = (
                    line.l10n_ae_vat_amount / total_tax_before_discount) * total_tax_reduction
                line.prorated_tax = line.l10n_ae_vat_amount - \
                    abs(prorated_reduction)
