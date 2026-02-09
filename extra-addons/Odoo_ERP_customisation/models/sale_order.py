# -*- coding: utf-8 -*-

from odoo import fields, models, api
from odoo.exceptions import UserError
from datetime import timedelta
import math


class RentalSaleOrder(models.Model):
    _inherit = 'sale.order'

    start_time = fields.Datetime(
        string='Event Start Date',
        tracking=True, required=True,
    )
    end_time = fields.Datetime(
        string='Event End Date',
        tracking=True, required=True,
    )
    event_date = fields.Date("Event Date", required=True)
    transaction_saved_under = fields.Many2one(
        'project.project', string="Event Name")

    state = fields.Selection(
        selection_add=[
            ('waiting', 'Discount Approval'),
            ('stock_waiting', 'Stock Availabilty Approval'),
            ('rented', 'Rented'),
        ],
        ondelete={
            'rented': 'cascade',
        },
    )

    po_number = fields.Char("PO Number")
    po_date = fields.Date("PO Date")
    contact_person = fields.Many2one(
        "res.partner", required=True, tracking=True)
    contact_delivery_address = fields.Many2one(
        'res.partner', string="Delivery Address")
    buffer_time = fields.Float(
        "Buffer Time (hours)", default=lambda self: self.env.company.buffer_hours)

    discount_total = fields.Monetary(
        compute="_compute_discount_total",
        string="Discount",
        currency_field="currency_id",
        store=True,
    )

    security_deposit = fields.Float(
        'Security Deposit',
        digits='Product Price',
        default=0.0,
    )

    @api.depends("order_line.discount_total")
    def _compute_discount_total(self):
        for order in self:
            global_discount = 0
            for lines in order.order_line:
                if lines.product_id.id == self.env.company.sale_discount_product_id.id:
                    global_discount += lines.price_subtotal

            order.update(
                {
                    "discount_total": global_discount,
                }
            )

    @api.onchange('start_time')
    def onchange_event_start_time(self):
        self.commitment_date = self.start_time

    def action_rented(self):
        if self.po_date and self.po_number:
            self.state = 'rented'
        else:
            raise UserError("Po Number & date is Mandatory To Rent Order")

    def action_open_rental_product(self):
        total_days = 0
        if self.start_time and self.end_time:
            # Ensure end_time is not before start_time to avoid negative values
            if self.end_time < self.start_time:
                # You could raise an error here or just default to 1 day
                total_days = 1
            else:
                # --- START OF MODIFIED LOGIC ---
                # Calculate the total duration in seconds
                duration_in_seconds = (self.end_time - self.start_time).total_seconds()
                
                # If the duration is exactly 0, treat it as one day.
                if duration_in_seconds == 0:
                    total_days = 1
                else:
                    # Convert seconds to days and round UP to the nearest whole number
                    # (86400 seconds in a day)
                    total_days = math.ceil(duration_in_seconds / 86400.0)
                # --- END OF MODIFIED LOGIC ---

        rental_uom = self.env['uom.uom'].search([('name', '=', 'Day(s)')])
        context = {
            'default_rental_tenure_type': 'standard',
            'default_rental_tenure': float(total_days),
            'default_rental_uom_id': rental_uom.id
        }
        return {
            'name': 'Add Rental Product',
            'view_mode': 'form',
            'res_model': 'wk.rental.order.wizard',
            'type': 'ir.actions.act_window',
            'target': 'new',
            'context': context,
        }

    def action_approve(self):
        if self.env.company.stock_check:
            if self.order_line and self.env.company.stock_check == 'on_hand_qty':
                for line in self.order_line:
                    if line.product_id.detailed_type == 'product' and line.product_uom_qty > line.product_available_qty:
                        self.state = 'stock_waiting'
                        self.stock_approval_notification()
                        return True
            if self.order_line and self.env.company.stock_check == 'forcasted_qty':
                for line in self.order_line:
                    if line.product_id.detailed_type == 'product' and line.product_uom_qty > line.product_forcasted_qty:
                        self.state = 'stock_waiting'
                        self.stock_approval_notification()
                        return True
        self.state = 'draft'
        res = super(RentalSaleOrder, self).action_confirm()
        self.create_in_picking()
        return res

    def action_approve_from_stock(self):
        self.state = 'draft'
        res = super(RentalSaleOrder, self).action_confirm()
        self.create_in_picking()
        return res

    def action_confirm(self):
        if self.sudo().company_id.validation_limit != 0.0:
            for line in self.order_line:
                if line.discount > self.sudo().company_id.validation_limit:
                    self.state = 'waiting'
                    self.send_aprroval_mail()
                    self.discount_approval_notification()
                    return True
        if self.env.company.stock_check:
            if self.order_line and self.env.company.stock_check == 'on_hand_qty':
                for line in self.order_line:
                    if line.product_id.detailed_type == 'product' and line.product_uom_qty > line.product_available_qty:
                        self.state = 'stock_waiting'
                        self.stock_approval_notification()
                        return True
            if self.order_line and self.env.company.stock_check == 'forcasted_qty':
                for line in self.order_line:
                    if line.product_id.detailed_type == 'product' and line.product_uom_qty > line.product_forcasted_qty:
                        self.state = 'stock_waiting'
                        self.stock_approval_notification()
                        return True
        res = super(RentalSaleOrder, self).action_confirm()
        self.create_in_picking()
        return res

    def send_aprroval_mail(self):
        """Send discount approval email with link to the quotation."""
        mail_to_be_sent = []
        all_users = self.env['res.users'].search([])
        
        # Generate the URL to access the quotation
        base_url = self.env['ir.config_parameter'].sudo().get_param('web.base.url')
        quotation_url = f"{base_url}/web#id={self.id}&model=sale.order&view_type=form"
        
        for user in all_users:
            if user.has_group('sales_team.group_sale_manager'):
                mail_to_be_sent.append(user)
        
        for mail_send in mail_to_be_sent:
            # Create the email body with HTML link
            email_body = f"""
            <p>Discount Applied More than the Allowed Range by {self.user_id.name} 
            For Order <strong>{self.name}</strong> and Customer <strong>{self.partner_id.name}</strong>, 
            Needs your Approval.</p>
            
            <p>Please review and approve the quotation by clicking the link below:</p>
            <p><a href="{quotation_url}" style="background-color: #875A7B; color: white; padding: 10px 20px; text-decoration: none; border-radius: 5px;">
            Approve Quotation
            </a></p>
            
            <p>Or copy and paste this link in your browser:<br/>
            {quotation_url}</p>
            """

            vals = {
                'subject': f'Discount Approval for Order {self.name}',
                'body_html': email_body,
                'email_to': mail_send.partner_id.email,
                'auto_delete': False,
                'email_from': self.company_id.email_formatted,
            }

            mail_id = self.env['mail.mail'].sudo().create(vals)
            mail_id.sudo().send()

    def stock_approval_notification(self):
        stock_manager = self.env.ref("stock.group_stock_manager").users
        for user in stock_manager:
            self.env['user.push.notification'].create_user_notification(
                user=user, name="Rental Stock Approval", description="Rental Low Stock For %s" % (self.name), res_model="sale.order", res_id=self.id)

    def discount_approval_notification(self):
        stock_manager = self.env.ref("sales_team.group_sale_manager").users
        for user in stock_manager:
            self.env['user.push.notification'].create_user_notification(
                user=user, name="Rental Discount Approval", description="Rental More Discount Appiled %s" % (self.name), res_model="sale.order", res_id=self.id)

    def create_in_picking(self):
        customer_location = self.env['stock.warehouse'].search(
            [('company_id', '=', self.company_id.id)], limit=1).in_type_id
        stock_location = self.env['stock.warehouse'].search(
            [('company_id', '=', self.company_id.id)], limit=1).lot_stock_id
        # Schedule return
        move_ids = []
        for line in self.order_line:
            if line.product_id.detailed_type == 'product':
                move_vals = {
                    'name': 'In x %s' % line.product_id.name,
                    'product_id': line.product_id.id,
                    'location_id': customer_location.id,
                    'location_dest_id': stock_location.id,
                    'product_uom_qty': line.product_uom_qty,
                    'product_uom': line.product_id.uom_id.id,
                    'group_id': line.order_id.procurement_group_id.id
                }
                move_ids.append((0, 0, move_vals))
        scheduled_date = False
        if self.end_time:
            scheduled_date = self.end_time + timedelta(hours=self.buffer_time)
        picking_type = self.env['stock.picking.type'].search(
            [('warehouse_id', '=', self.warehouse_id.id), ('code', '=', 'incoming'), ('company_id', '=', self.company_id.id)])
        picking = self.env['stock.picking'].create({
            'origin': self.name,
            'buffer_time': self.buffer_time,
            'partner_id': self.partner_id.id,
            'picking_type_id': picking_type.id,
            'location_id': customer_location.id,
            'location_dest_id': stock_location.id,
            'move_ids': move_ids,
            'state': 'draft',
            'scheduled_date': scheduled_date
        })
        # picking.action_confirm()
        picking.action_confirm()
        picking.action_assign()

    def action_print_quotation_report(self):
        return self.env.ref('quotation_report.action_quotation_report').report_action(self)

    def action_cross_hire(self):
        product_ids = self.order_line.mapped('product_id').ids
        context = {
            'default_order_line_products': product_ids,
            'default_is_cross_hire': True
        }
        return {
            'name': 'Cross Hire',
            'view_mode': 'form',
            'res_model': 'cross.hire',
            'type': 'ir.actions.act_window',
            'target': 'new',
            'context': context,
        }
