# -*- coding: utf-8 -*-

from odoo import api, fields, models, _
from odoo.exceptions import UserError, ValidationError
import requests
import json
import base64
import os
import logging
_logger = logging.getLogger(__name__)

class SaleOrder(models.Model):
    _inherit = 'sale.order'
    media_id = fields.Char("Meta Media ID", copy=False)
    reply_data = fields.Text("API Response")

    def acs_get_media_id(self):
        company = self.env.user.company_id
        file_dir = os.path.dirname(os.path.realpath(__file__))
        if not os.access(file_dir, os.W_OK):
            raise ValidationError(_("Module Location %s does not have Write Access.") % (file_dir))

        report = self.env.ref('quotation_report.action_quotation_report')
        pdf_content, dummy = self.env['ir.actions.report'].sudo().with_context(lang=self.partner_id.lang)._render_qweb_pdf(report, self.id)
        file_name = "Sale Quotation"
        
        # doc_file = base64.decodebytes(self.quotation_report)
        file_name = file_name.replace('/',' ').replace(' ','_')
        file_path = os.path.join(file_dir, file_name)

        fp = open(os.path.join(file_dir, file_name), 'wb')
        fp.write(pdf_content)
        fp.close()

        media_headers = {
            'Authorization': 'Bearer %s' % (company.whatsapp_meta_token)
        }
        Media_URL = "%s/%s/media" % (company.whatsapp_meta_url,company.whatsapp_meta_phone_number_id)
        media_data = {
            "messaging_product": "whatsapp"
        }
        
        files = [('file',(file_name,open(file_path,'rb'),"application/pdf"))]
        reply = requests.request("POST", Media_URL, headers=media_headers, data=media_data, files=files)
        if reply.status_code==200:
            self.media_id = json.loads(reply.text).get('id')
            os.remove(file_path)
        else:
            _logger.warning('API Response : %s', reply.text)
            #self.reply_data = reply.text


    def send_message(self):
        company = self.env.user.company_id
        file_name = f"Quotation Report {self.name}"

        # Step 1 - Gather phone numbers using your custom field
        recipients = set()
        # Add the main Customer's mobile
        if self.partner_id and self.partner_id.mobile:
            recipients.add(self.partner_id.mobile)
        # MODIFIED: Add the mobile from your custom 'contact_person' field
        if self.contact_person and self.contact_person.mobile:
            recipients.add(self.contact_person.mobile)

        if not recipients:
            raise UserError(_("No valid mobile numbers found for the Customer or the Contact Person."))


        # Safely get text values with empty string fallback
        user_name = self.partner_id.name if self.partner_id and self.partner_id.name else "N/A" ""
        order_number = self.name if self.name else "N/A" ""
        company_name = self.company_id.name if self.company_id and self.company_id.name else "N/A" ""
    
        # Safely handle numeric/currency values
        order_amount_total = str(self.amount_total) if self.amount_total is not False else "N/A" ""
        currency_symbol = self.currency_id.symbol if self.currency_id else "N/A" ""
    
        # Handle delivery address safely
        delivery_address_parts = []
        if self.partner_shipping_id:
            delivery_partner = self.partner_shipping_id
            if delivery_partner.name:
                delivery_address_parts.append(delivery_partner.name)
            if delivery_partner.street:
                delivery_address_parts.append(delivery_partner.street)
            if delivery_partner.street2:
                delivery_address_parts.append(delivery_partner.street2)
            if delivery_partner.city:
                delivery_address_parts.append(delivery_partner.city)
            if delivery_partner.zip:
                delivery_address_parts.append(delivery_partner.zip)
            if delivery_partner.state_id and delivery_partner.state_id.name:
                delivery_address_parts.append(delivery_partner.state_id.name)
            if delivery_partner.country_id and delivery_partner.country_id.name:
                delivery_address_parts.append(delivery_partner.country_id.name)
    
        delivery_address = ", ".join(delivery_address_parts) if delivery_address_parts else "N/A" ""
    
        # Safely get contact info
        user_mobile = self.partner_shipping_id.mobile if self.partner_shipping_id and self.partner_shipping_id.mobile else "N/A"
        user_email = self.partner_shipping_id.email if self.partner_shipping_id and self.partner_shipping_id.email else "N/A"
        
        # Safely get POC info
        poc_user_name = self.env.user.partner_id.name if hasattr(self.env.user, 'partner_id') and self.env.user.partner_id else "N/A" ""
        poc_user_mobile = self.env.user.partner_id.mobile if hasattr(self.env.user, 'partner_id') and self.env.user.partner_id else "N/A" ""
    
        # Safely format dates
        event_start_date = self.start_time.strftime('%d-%b-%Y') if self.start_time else "N/A" ""
        event_end_date = self.end_time.strftime('%d-%b-%Y') if self.end_time else "N/A" ""
        if not self.media_id:
            self.acs_get_media_id()
        # if self:
        #     for rec in self:
        #         txt_message = ""
        #         if rec.partner_id:
        #             if rec.order_line:
        #                 for sale_line in rec.order_line:
        #                     if sale_line.display_type != 'line_note' and sale_line.display_type != 'line_section':
        #                         txt_message += f"{sale_line.product_id.name or 'N/A'}"
        #                         txt_message += f" Qty: {sale_line.product_uom_qty}"
        #                         txt_message += f" Price: {sale_line.price_unit}{str(sale_line.order_id.currency_id.symbol)}"
        #                         if sale_line.discount > 0.00:
        #                             txt_message += f" Discount: {sale_line.discount}{str(sale_line.order_id.currency_id.symbol)}"
        #                         txt_message += " | "; 
        #     rec.text_message_api = txt_message.replace('&', '%26')
        headers = {
            'Content-type': 'application/json',
            'Authorization': 'Bearer %s' % (company.whatsapp_meta_token)
        }

        # Prepare parameters ensuring none are empty
        parameters = [
            {"type": "text", "text": user_name or "N/A"},
            {"type": "text", "text": company_name or "N/A"},
            {"type": "text", "text": order_number or "N/A"},
            {"type": "text", "text": order_amount_total or "N/A"},
            {"type": "text", "text": currency_symbol or "N/A"},
            {"type": "text", "text": delivery_address or "N/A"},
            {"type": "text", "text": user_mobile or "N/A"},
            {"type": "text", "text": user_email or "N/A"},
            {"type": "text", "text": poc_user_name or "N/A"},
            {"type": "text", "text": poc_user_mobile or "N/A"},
            {"type": "text", "text": event_start_date or "N/A"},
            {"type": "text", "text": event_end_date or "N/A"},
            {"type": "text", "text": order_amount_total or "N/A"},
            {"type": "text", "text": currency_symbol or "N/A"}
        ]
        message = {
                "messaging_product": "whatsapp", 
                #"to": self.partner_id.mobile
        }
        message["type"] = "template"
        message["template"] = { 
            "name": "send_pdf_quotes", 
            "language": { 
                "code": "en_US"
            },
            "components": [
            {
            "type": "header",
            "parameters": [
                {
                "type": "document",
                "document": {
                    "id" : self.media_id,
                    "filename": file_name.replace('/',' ').replace(' ','_'),
                }
                }
            ]
            },
            {
            "type": "body",
            "parameters": parameters
            }
        ]
        }
        URL = "%s/%s/messages" % (company.whatsapp_meta_url,company.whatsapp_meta_phone_number_id)
        success_count = 0
        base_message = {
            "messaging_product": "whatsapp",
            "type": "template",
            "template": {
                "name": "send_pdf_quotes",
                "language": {
                    "code": "en_US"
                },
                "components": [
                    {
                        "type": "header",
                        "parameters": [
                            {
                                "type": "document",
                                "document": {
                                    "id": self.media_id,
                                    "filename": file_name.replace('/',' ').replace(' ','_'),
                                }
                            }
                        ]
                    },
                    {
                        "type": "body",
                        "parameters": parameters
                    }
                ]
            }
        }
        # --- START OF NEW LOGIC ---

        success_count = 0
        failure_count = 0
        
        for number in recipients:
            message_payload = base_message.copy()
            message_payload["to"] = number
            
            try:
                reply = requests.post(URL, data=json.dumps(message_payload), headers=headers, timeout=10)
                
                # Log the full response for every attempt
                _logger.info(
                    "WhatsApp API attempt to %s. Status: %s, Response: %s", 
                    number, reply.status_code, reply.text
                )
                
                if reply.status_code == 200:
                    success_count += 1
                else:
                    failure_count += 1
            
            except requests.exceptions.RequestException as e:
                failure_count += 1
                _logger.error("WhatsApp request failed for number %s: %s", number, e)

        # Set the simple string status on the 'reply_data' field
        if success_count > 0 and failure_count == 0:
            self.reply_data = f"Message sent successfully to {success_count} recipient(s)."
            title = _("Success!")
            message = self.reply_data
            msg_type = 'success'
        elif success_count > 0 and failure_count > 0:
            self.reply_data = f"Sent to {success_count}, but failed for {failure_count}. See logs."
            title = _("Partial Success")
            message = self.reply_data
            msg_type = 'warning'
        else:
            self.reply_data = f"Failed to send to {len(recipients)} recipients. See logs."
            title = _("Failed!")
            message = "Message sending failed. Please check logs for technical details."
            msg_type = 'danger'
        
        # --- END OF NEW LOGIC ---

        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': title,
                'type' : msg_type,
                'message': message,
                'sticky': False,
            }
        }
        

    def send_quotation_whatsapp(self):
        self.send_message()

class PurchaseOrder(models.Model):
    _inherit = 'purchase.order'

    media_id = fields.Char("Meta Media ID", copy=False)
    reply_data = fields.Text("API Response")

    def acs_get_media_id(self):
        company = self.env.user.company_id
        file_dir = os.path.dirname(os.path.realpath(__file__))
        if not os.access(file_dir, os.W_OK):
            raise ValidationError(_("Module Location %s does not have Write Access.") % (file_dir))

        report = self.env.ref('purchase.action_report_purchase_order')
        pdf_content, dummy = self.env['ir.actions.report'].sudo().with_context(lang=self.partner_id.lang)._render_qweb_pdf(report, self.id)
        file_name = "Purchase Quotation"
        # doc_file = base64.decodebytes(self.quotation_report)
        file_name = file_name.replace('/',' ').replace(' ','_')
        file_path = os.path.join(file_dir, file_name)

        fp = open(os.path.join(file_dir, file_name), 'wb')
        fp.write(pdf_content)
        fp.close()

        media_headers = {
            'Authorization': 'Bearer %s' % (company.whatsapp_meta_token)
        }
        Media_URL = "%s/%s/media" % (company.whatsapp_meta_url,company.whatsapp_meta_phone_number_id)
        media_data = {
            "messaging_product": "whatsapp"
        }
        
        files = [('file',(file_name,open(file_path,'rb'),"application/pdf"))]
        reply = requests.request("POST", Media_URL, headers=media_headers, data=media_data, files=files)
        if reply.status_code==200:
            self.media_id = json.loads(reply.text).get('id')
            os.remove(file_path)
        else:
            self.reply_data = reply.text
            _logger.warning('API Response : %s', reply.text)


    def send_message(self):
        company = self.env.user.company_id
        file_name = "Purchase Report"
        # Safely get text values with proper None checks
        user_name = getattr(self.partner_id, 'name', None) or "N/A"
        order_number = getattr(self, 'name', None) or "N/A"
        company_name = getattr(self.company_id, 'name', None) or "N/A"

        # Safely handle numeric/currency values
        order_amount_total = str(getattr(self, 'amount_total', 0)) or "N/A"
        currency_symbol = getattr(getattr(self, 'currency_id', None), 'symbol', None) or "N/A"

        # Handle delivery address safely with None checks
        delivery_address_parts = []
        shipping_partner = getattr(self, 'partner_shipping_id', None)
        if shipping_partner:
            delivery_partner = shipping_partner
            if getattr(delivery_partner, 'name', None):
                delivery_address_parts.append(delivery_partner.name)
            if getattr(delivery_partner, 'street', None):
                delivery_address_parts.append(delivery_partner.street)
            if getattr(delivery_partner, 'street2', None):
                delivery_address_parts.append(delivery_partner.street2)
            if getattr(delivery_partner, 'city', None):
                delivery_address_parts.append(delivery_partner.city)
            if getattr(delivery_partner, 'zip', None):
                delivery_address_parts.append(delivery_partner.zip)
            if getattr(getattr(delivery_partner, 'state_id', None), 'name', None):
                delivery_address_parts.append(delivery_partner.state_id.name)
            if getattr(getattr(delivery_partner, 'country_id', None), 'name', None):
                delivery_address_parts.append(delivery_partner.country_id.name)

        delivery_address = ", ".join(delivery_address_parts) if delivery_address_parts else "N/A"

        # Safely get contact info with None checks
        user_mobile = getattr(getattr(self, 'partner_shipping_id', None), 'mobile', None) or "N/A"
        user_email = getattr(getattr(self, 'partner_shipping_id', None), 'email', None) or "N/A"

        # Safely get POC info with None checks
        poc_user_name = getattr(getattr(self.env.user, 'partner_id', None), 'name', None) or "N/A"
        poc_user_mobile = getattr(getattr(self.env.user, 'partner_id', None), 'mobile', None) or "N/A"

        # Safely format dates with None checks
        event_start_date = getattr(self, 'start_time', None) and self.start_time.strftime('%d-%b-%Y') or "N/A"
        event_end_date = getattr(self, 'end_time', None) and self.end_time.strftime('%d-%b-%Y') or "N/A"

        if not self.media_id:
            self.acs_get_media_id()
        # if self:
        #     for rec in self:
        #         txt_message = ""
        #         if rec.partner_id:
        #             if rec.order_line:
        #                 for sale_line in rec.order_line:
        #                     if sale_line.display_type != 'line_note' and sale_line.display_type != 'line_section':
        #                         txt_message += f"{sale_line.product_id.name or 'N/A'}"
        #                         txt_message += f" Qty: {sale_line.product_uom_qty}"
        #                         txt_message += f" Price: {sale_line.price_unit}{str(sale_line.order_id.currency_id.symbol)}"
        #                         if sale_line.discount > 0.00:
        #                             txt_message += f" Discount: {sale_line.discount}{str(sale_line.order_id.currency_id.symbol)}"
        #                         txt_message += " | "; 
        #     rec.text_message_api = txt_message.replace('&', '%26')
        headers = {
            'Content-type': 'application/json',
            'Authorization': 'Bearer %s' % (company.whatsapp_meta_token)
        }

        # Prepare parameters ensuring none are empty
        parameters = [
            {"type": "text", "text": user_name or "N/A"},
            {"type": "text", "text": company_name or "N/A"},
            {"type": "text", "text": order_number or "N/A"},
            {"type": "text", "text": order_amount_total or "N/A"},
            {"type": "text", "text": currency_symbol or "N/A"},
            {"type": "text", "text": delivery_address or "N/A"},
            {"type": "text", "text": user_mobile or "N/A"},
            {"type": "text", "text": user_email or "N/A"},
            {"type": "text", "text": poc_user_name or "N/A"},
            {"type": "text", "text": poc_user_mobile or "N/A"},
            {"type": "text", "text": event_start_date or "N/A"},
            {"type": "text", "text": event_end_date or "N/A"},
            {"type": "text", "text": order_amount_total or "N/A"},
            {"type": "text", "text": currency_symbol or "N/A"}
        ]
        message = {
                "messaging_product": "whatsapp", 
                "to": self.partner_id.mobile
        }
        message["type"] = "template"
        message["template"] = { 
            "name": "send_pdf_quotes", 
            "language": { 
                "code": "en"
            },
            "components": [
            {
            "type": "header",
            "parameters": [
                {
                "type": "document",
                "document": {
                    "id" : self.media_id,
                    "filename": file_name.replace('/',' ').replace(' ','_'),
                }
                }
            ]
            },
            {
            "type": "body",
            "parameters": parameters
            }
        ]
        }
        URL = "%s/%s/messages" % (company.whatsapp_meta_url,company.whatsapp_meta_phone_number_id)

        reply = requests.post(URL, data=json.dumps(message), headers=headers)
        # Log the full technical response for debugging
        _logger.info("WhatsApp API Response: %s", reply.text)

        if reply.status_code == 200:
            # If successful, save a simple success message
            self.reply_data = "Message sent successfully."
            title = _("Successfully!")
            message = _("Message has been sent Successfully!")
            msg_type = 'success'
        else:
            # If failed, save a simple failure message
            self.reply_data = "Failed to send message. Please check the logs for details."
            title = _("Failed!")
            message = _("Message has failed! See logs for the technical reason.")
            msg_type = 'warning'


        response = json.loads(reply.text)
        error_detail = response.get("error", {}).get("message")
        if error_detail:
            _logger.warning('API Response : %s', error_detail)
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': title,
                'type' : msg_type,
                'message': message,
                'sticky': False,
            }
        }

    def send_quotation_whatsapp(self):
        self.send_message()


class AccountMove(models.Model):
    _inherit = 'account.move'

    media_id = fields.Char("Meta Media ID", copy=False)
    reply_data = fields.Text('API Response')

    def acs_get_media_id(self):
        company = self.env.user.company_id
        file_dir = os.path.dirname(os.path.realpath(__file__))
        if not os.access(file_dir, os.W_OK):
            raise ValidationError(_("Module Location %s does not have Write Access.") % (file_dir))

        report = self.env.ref('account.account_invoices')
        pdf_content, dummy = self.env['ir.actions.report'].sudo().with_context(lang=self.partner_id.lang)._render_qweb_pdf(report, self.id)
        file_name = "Invoice"
        # doc_file = base64.decodebytes(self.quotation_report)
        file_name = file_name.replace('/',' ').replace(' ','_')
        file_path = os.path.join(file_dir, file_name)

        fp = open(os.path.join(file_dir, file_name), 'wb')
        fp.write(pdf_content)
        fp.close()

        media_headers = {
            'Authorization': 'Bearer %s' % (company.whatsapp_meta_token)
        }
        Media_URL = "%s/%s/media" % (company.whatsapp_meta_url,company.whatsapp_meta_phone_number_id)
        media_data = {
            "messaging_product": "whatsapp"
        }
        
        files = [('file',(file_name,open(file_path,'rb'),"application/pdf"))]
        reply = requests.request("POST", Media_URL, headers=media_headers, data=media_data, files=files)
        if reply.status_code==200:
            self.media_id = json.loads(reply.text).get('id')
            os.remove(file_path)
        else:
            self.reply_data = reply.text
            _logger.warning('API Response : %s', reply.text)


    def send_message(self):
        company = self.env.user.company_id
        file_name = "Invoice"
        # Safely get text values with proper None checks
        user_name = getattr(self.partner_id, 'name', None) or "N/A"
        order_number = getattr(self, 'name', None) or "N/A"
        company_name = getattr(self.company_id, 'name', None) or "N/A"

        # Safely handle numeric/currency values
        order_amount_total = str(getattr(self, 'amount_total', 0)) or "N/A"
        currency_symbol = getattr(getattr(self, 'currency_id', None), 'symbol', None) or "N/A"

        # Handle delivery address safely with None checks
        delivery_address_parts = []
        shipping_partner = getattr(self, 'partner_shipping_id', None)
        if shipping_partner:
            delivery_partner = shipping_partner
            if getattr(delivery_partner, 'name', None):
                delivery_address_parts.append(delivery_partner.name)
            if getattr(delivery_partner, 'street', None):
                delivery_address_parts.append(delivery_partner.street)
            if getattr(delivery_partner, 'street2', None):
                delivery_address_parts.append(delivery_partner.street2)
            if getattr(delivery_partner, 'city', None):
                delivery_address_parts.append(delivery_partner.city)
            if getattr(delivery_partner, 'zip', None):
                delivery_address_parts.append(delivery_partner.zip)
            if getattr(getattr(delivery_partner, 'state_id', None), 'name', None):
                delivery_address_parts.append(delivery_partner.state_id.name)
            if getattr(getattr(delivery_partner, 'country_id', None), 'name', None):
                delivery_address_parts.append(delivery_partner.country_id.name)

        delivery_address = ", ".join(delivery_address_parts) if delivery_address_parts else "N/A"

        # Safely get contact info with None checks
        user_mobile = getattr(getattr(self, 'partner_shipping_id', None), 'mobile', None) or "N/A"
        user_email = getattr(getattr(self, 'partner_shipping_id', None), 'email', None) or "N/A"

        # Safely get POC info with None checks
        poc_user_name = getattr(getattr(self.env.user, 'partner_id', None), 'name', None) or "N/A"
        poc_user_mobile = getattr(getattr(self.env.user, 'partner_id', None), 'mobile', None) or "N/A"

        # Safely format dates with None checks
        event_start_date = getattr(self, 'start_time', None) and self.start_time.strftime('%d-%b-%Y') or "N/A"
        event_end_date = getattr(self, 'end_time', None) and self.end_time.strftime('%d-%b-%Y') or "N/A"

        if not self.media_id:
            self.acs_get_media_id()
        headers = {
            'Content-type': 'application/json',
            'Authorization': 'Bearer %s' % (company.whatsapp_meta_token)
        }

        # Prepare parameters ensuring none are empty
        parameters = [
            {"type": "text", "text": user_name or "N/A"},
            {"type": "text", "text": company_name or "N/A"},
            {"type": "text", "text": order_number or "N/A"},
            {"type": "text", "text": order_amount_total or "N/A"},
            {"type": "text", "text": currency_symbol or "N/A"},
            {"type": "text", "text": delivery_address or "N/A"},
            {"type": "text", "text": user_mobile or "N/A"},
            {"type": "text", "text": user_email or "N/A"},
            {"type": "text", "text": poc_user_name or "N/A"},
            {"type": "text", "text": poc_user_mobile or "N/A"},
            {"type": "text", "text": event_start_date or "N/A"},
            {"type": "text", "text": event_end_date or "N/A"},
            {"type": "text", "text": order_amount_total or "N/A"},
            {"type": "text", "text": currency_symbol or "N/A"}
        ]

        message = {
                "messaging_product": "whatsapp", 
                "to": self.partner_id.mobile
        }
        message["type"] = "template"
        message["template"] = { 
            "name": "send_pdf_quotes", 
            "language": { 
                "code": "en"
            },
            "components": [
            {
            "type": "header",
            "parameters": [
                {
                "type": "document",
                "document": {
                    "id" : self.media_id,
                    "filename": file_name.replace('/',' ').replace(' ','_'),
                }
                }
            ]
            },
            {
            "type": "body",
            "parameters": parameters
            }
        ]
        }
        URL = "%s/%s/messages" % (company.whatsapp_meta_url,company.whatsapp_meta_phone_number_id)

        reply = requests.post(URL, data=json.dumps(message), headers=headers)
        # Log the full technical response for debugging
        _logger.info("WhatsApp API Response: %s", reply.text)

        if reply.status_code == 200:
            # If successful, save a simple success message
            self.reply_data = "Message sent successfully."
            title = _("Successfully!")
            message = _("Message has been sent Successfully!")
            msg_type = 'success'
        else:
            # If failed, save a simple failure message
            self.reply_data = "Failed to send message. Please check the logs for details."
            title = _("Failed!")
            message = _("Message has failed! See logs for the technical reason.")
            msg_type = 'warning'


        response = json.loads(reply.text)
        error_detail = response.get("error", {}).get("message")
        if error_detail:
            _logger.warning('API Response : %s', error_detail)
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': title,
                'type' : msg_type,
                'message': message,
                'sticky': False,
            }
        }

    def send_quotation_whatsapp(self):
        self.send_message()

class ResCompany(models.Model):
    _inherit = 'res.company'

    whatsapp_meta_url = fields.Char(string='WhatsApp Meta API URL', default='https://graph.facebook.com/v17.0')
    whatsapp_meta_phone_number_id = fields.Char(string='Phone Number ID')
    whatsapp_meta_token = fields.Char(string='Meta Token')
    whatsapp_business_acccountid = fields.Char("Whatsapp Business Account ID")
    app_id = fields.Char("App ID")
    app_secret = fields.Char("APP_SECRET")

class StockPicking(models.Model):
    _inherit = 'stock.picking'
    
    media_id = fields.Char("Meta Media ID", copy=False)
    reply_data = fields.Text('API Response')

    def acs_get_media_id(self):
        company = self.env.user.company_id
        file_dir = os.path.dirname(os.path.realpath(__file__))
        if not os.access(file_dir, os.W_OK):
            raise ValidationError(_("Module Location %s does not have Write Access.") % (file_dir))

        # Choose appropriate report based on picking type
        if self.picking_type_id.code == 'outgoing':
            report = self.env.ref('stock.action_report_delivery')
        else:
            report = self.env.ref('stock.action_report_picking')

        pdf_content, dummy = self.env['ir.actions.report'].sudo().with_context(lang=self.partner_id.lang)._render_qweb_pdf(report, self.id)
        file_name = f"{self.picking_type_id.name} {self.name}"
        
        file_name = file_name.replace('/',' ').replace(' ','_')
        file_path = os.path.join(file_dir, file_name)

        fp = open(os.path.join(file_dir, file_name), 'wb')
        fp.write(pdf_content)
        fp.close()

        media_headers = {
            'Authorization': 'Bearer %s' % (company.whatsapp_meta_token)
        }
        Media_URL = "%s/%s/media" % (company.whatsapp_meta_url,company.whatsapp_meta_phone_number_id)
        media_data = {
            "messaging_product": "whatsapp"
        }
        
        files = [('file',(file_name,open(file_path,'rb'),"application/pdf"))]
        reply = requests.request("POST", Media_URL, headers=media_headers, data=media_data, files=files)
        if reply.status_code==200:
            self.media_id = json.loads(reply.text).get('id')
            os.remove(file_path)
        else:
            _logger.warning('API Response : %s', reply.text)

    def send_message(self):
        company = self.env.user.company_id
        file_name = f"{self.picking_type_id.name} {self.name}"

        # Collect mobile numbers
        numbers = set()
        if self.sale_id and self.sale_id.contact_person and self.sale_id.contact_person.mobile:
            numbers.add(self.sale_id.contact_person.mobile)
        if self.env.user and self.env.user.partner_id and self.env.user.partner_id.mobile:
            numbers.add(self.env.user.partner_id.mobile)
        
        if not numbers:
            raise UserError(_("No mobile numbers found for sending WhatsApp message."))

        # Safely get text values with proper None checks
        user_name = getattr(self.partner_id, 'name', None) or "N/A"
        order_number = self.sale_id.name if self.sale_id else "N/A"
        company_name = getattr(self.company_id, 'name', None) or "N/A"

        # Safely format dates using standard Odoo fields
        # Template placeholder {{3}} and {{4}} for Setup Date and Time
        setup_date = self.scheduled_date.strftime('%d-%b-%Y') if self.scheduled_date else "N/A"
        setup_time = self.scheduled_date.strftime('%H:%M') if self.scheduled_date else "N/A"
        
        # Handle delivery address safely with None checks
        delivery_address_parts = []
        shipping_partner = getattr(self, 'partner_shipping_id', None)
        if shipping_partner:
            delivery_partner = shipping_partner
            if getattr(delivery_partner, 'name', None):
                delivery_address_parts.append(delivery_partner.name)
            if getattr(delivery_partner, 'street', None):
                delivery_address_parts.append(delivery_partner.street)
            if getattr(delivery_partner, 'street2', None):
                delivery_address_parts.append(delivery_partner.street2)
            if getattr(delivery_partner, 'city', None):
                delivery_address_parts.append(delivery_partner.city)
            if getattr(delivery_partner, 'zip', None):
                delivery_address_parts.append(delivery_partner.zip)
            if getattr(getattr(delivery_partner, 'state_id', None), 'name', None):
                delivery_address_parts.append(delivery_partner.state_id.name)
            if getattr(getattr(delivery_partner, 'country_id', None), 'name', None):
                delivery_address_parts.append(delivery_partner.country_id.name)

        delivery_address = ", ".join(delivery_address_parts) if delivery_address_parts else "N/A"

        # Safely get POC info with None checks
        poc_user_name = getattr(getattr(self.env.user, 'partner_id', None), 'name', None) or "N/A"
        poc_user_mobile = getattr(getattr(self.env.user, 'partner_id', None), 'mobile', None) or "N/A"

        # Template placeholder {{8}} and {{9}} for Pickup Date and Time
        pickup_date = self.date_deadline.strftime('%d-%b-%Y') if self.date_deadline else "N/A"
        pickup_time = self.date_deadline.strftime('%H:%M') if self.date_deadline else "N/A"
        
        # Build product details
        # product_details = []
        # for move in self.move_ids_without_package:
        #     product_details.append(f"{move.product_id.name} - Qty: {move.product_uom_qty}")
        #products_text = " | ".join(product_details)

        if not self.media_id:
            self.acs_get_media_id()

        headers = {
            'Content-type': 'application/json',
            'Authorization': 'Bearer %s' % (company.whatsapp_meta_token)
        }

        # Prepare parameters ensuring none are empty
        parameters = [
            {"type": "text", "text": user_name or "N/A"},
            {"type": "text", "text": company_name or "N/A"},
            {"type": "text", "text": order_number or "N/A"},
            {"type": "text", "text": setup_date or "N/A"},
            {"type": "text", "text": setup_time or "N/A"},
            {"type": "text", "text": delivery_address or "N/A"},
            {"type": "text", "text": poc_user_name or "N/A"},
            {"type": "text", "text": poc_user_mobile or "N/A"},
            {"type": "text", "text": pickup_date or "N/A"},
            {"type": "text", "text": pickup_time or "N/A"},
        ]

        base_message = {
            "messaging_product": "whatsapp",
            "type": "template",
            "template": {
                "name": "send_pdf_delivery",
                "language": {
                    "code": "en_US"
                },
                "components": [
                    {
                        "type": "header",
                        "parameters": [
                            {
                                "type": "document",
                                "document": {
                                    "id": self.media_id,
                                    "filename": file_name.replace('/',' ').replace(' ','_'),
                                }
                            }
                        ]
                    },
                    {
                        "type": "body",
                        "parameters": parameters
                    }
                ]
            }
        }

        URL = "%s/%s/messages" % (company.whatsapp_meta_url,company.whatsapp_meta_phone_number_id)
        # --- START OF MODIFIED LOGIC ---
        
        success_count = 0
        failure_count = 0

        for number in numbers:
            message_payload = base_message.copy()
            message_payload["to"] = number
            
            try:
                reply = requests.post(URL, data=json.dumps(message_payload), headers=headers, timeout=10)
                # Log the full technical response for every attempt
                _logger.info(
                    "WhatsApp API attempt to %s. Status: %s, Response: %s", 
                    number, reply.status_code, reply.text
                )
                
                if reply.status_code == 200:
                    success_count += 1
                else:
                    failure_count += 1
            
            except requests.exceptions.RequestException as e:
                failure_count += 1
                _logger.error("WhatsApp request failed for number %s: %s", number, e)

        # Set the simple string status on the 'reply_data' field
        if success_count > 0 and failure_count == 0:
            self.reply_data = f"Message sent successfully to {success_count} recipient(s)."
            title = _("Success!")
            message = self.reply_data
            msg_type = 'success'
        elif success_count > 0 and failure_count > 0:
            self.reply_data = f"Sent to {success_count}, but failed for {failure_count}. See logs."
            title = _("Partial Success")
            message = self.reply_data
            msg_type = 'warning'
        else:
            self.reply_data = f"Failed to send to {len(numbers)} recipients. See logs."
            title = _("Failed!")
            message = "Message sending failed. Please check logs for technical details."
            msg_type = 'danger'
        
        # --- END OF MODIFIED LOGIC ---

        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': title,
                'type' : msg_type,
                'message': message,
                'sticky': False,
            }
        }    
        

    def send_picking_whatsapp(self):
        self.send_message()

class whatsapp_integration(models.Model):
    _name = 'whatsapp.integration'

    number = fields.Char()
    file = fields.Binary()
    message = fields.Char("Name")
    reply_data = fields.Text()
    company_id = fields.Many2one('res.company')
    file_name =  fields.Char(string='File Name')
    media_id = fields.Char("Meta Media", copy=False)

    state =  fields.Selection([
        ('draft', 'Draft'),
        ('sent', 'Sent'),
    ], string='Status', default='draft')

    def acs_get_media_id(self):
        company = self.company_id
        file_dir = os.path.dirname(os.path.realpath(__file__))
        if not os.access(file_dir, os.W_OK):
            raise ValidationError(_("Module Location %s does not have Write Access.") % (file_dir))

        doc_file = base64.decodebytes(self.file)
        file_name = self.file_name.replace('/',' ').replace(' ','_')
        file_path = os.path.join(file_dir, file_name)

        fp = open(os.path.join(file_dir, file_name), 'wb')
        fp.write(doc_file)
        fp.close()

        media_headers = {
            'Authorization': 'Bearer %s' % (self.company_id.whatsapp_meta_token)
        }
        Media_URL = "%s/%s/media" % (self.company_id.whatsapp_meta_url,self.company_id.whatsapp_meta_phone_number_id)
        media_data = {
            "messaging_product": "whatsapp"
        }
        
        files = [('file',(file_name,open(file_path,'rb'),"application/pdf"))]
        reply = requests.request("POST", Media_URL, headers=media_headers, data=media_data, files=files)
        if reply.status_code==200:
            self.media_id = json.loads(reply.text).get('id')
            os.remove(file_path)
            print(reply.text)
        else:
            self.reply_data = reply.text
            print(reply.text)
            _logger.warning('API Response : %s', reply.text)


    def send_message(self):
        self.acs_get_media_id()
        headers = {
            'Content-type': 'application/json',
            'Authorization': 'Bearer %s' % (self.company_id.whatsapp_meta_token)
        }

        message = {
                "messaging_product": "whatsapp", 
                "to": self.number
        }
        message["type"] = "template"
        message["template"] = { 
            "name": "send_pdf_quotes", 
            "language": { 
                "code": "en_GB"
            },
            # "components": [{    //for send text message
            #     "type": "body"
            # }]

            "components": [
            {
            "type": "header",
            "parameters": [
                {
                "type": "document",
                "document": {
                    "id" : self.media_id,
                    "filename": self.file_name.replace('/',' ').replace(' ','_'),
                }
                }
            ]
            },
            {
            "type": "body",
            "parameters": [
                {
                "type": "text",
                "text": self.message
                },
            ]
            }
        ]
        }
        URL = "%s/%s/messages" % (self.company_id.whatsapp_meta_url,self.company_id.whatsapp_meta_phone_number_id)

        reply = requests.post(URL, data=json.dumps(message), headers=headers)
        # Log the full technical response for debugging
        _logger.info("WhatsApp API Response: %s", reply.text)

        if reply.status_code == 200:
            # If successful, save a simple success message
            self.reply_data = "Message sent successfully."
            title = _("Successfully!")
            message = _("Message has been sent Successfully!")
            msg_type = 'success'
        else:
            # If failed, save a simple failure message
            self.reply_data = "Failed to send message. Please check the logs for details."
            title = _("Failed!")
            message = _("Message has failed! See logs for the technical reason.")
            msg_type = 'warning'


        response = json.loads(reply.text)
        error_detail = response.get("error", {}).get("message")
        if error_detail:
            _logger.warning('API Response : %s', error_detail)
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': title,
                'type' : msg_type,
                'message': message,
                'sticky': False,
            }
        }

    def send_whatsapp_message(self):
        self.send_message()


