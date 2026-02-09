# -*- coding: utf-8 -*-
from odoo import http


# class WhatsappIntegration(http.Controller):
#     @http.route('/whatsapp_integration/whatsapp_integration', auth='public')
#     def index(self, **kw):
#         return "Hello, world"

#     @http.route('/whatsapp_integration/whatsapp_integration/objects', auth='public')
#     def list(self, **kw):
#         return http.request.render('whatsapp_integration.listing', {
#             'root': '/whatsapp_integration/whatsapp_integration',
#             'objects': http.request.env['whatsapp_integration.whatsapp_integration'].search([]),
#         })

#     @http.route('/whatsapp_integration/whatsapp_integration/objects/<model("whatsapp_integration.whatsapp_integration"):obj>', auth='public')
#     def object(self, obj, **kw):
#         return http.request.render('whatsapp_integration.object', {
#             'object': obj
#         })


from odoo import http
from odoo.http import request

class CustomAuthentication(http.Controller):

    @http.route('/web/session/authenticate', type='json', auth='none', methods=['POST'])
    def custom_authenticate(self, dbname, login=None, password=None, **kwargs):
        # Call the original authenticate method to perform the default authentication
        result = super(CustomAuthentication, self).authenticate(dbname, login, password)

        if result.get('result'):
            # Authentication successful, retrieve the user's record
            user = request.env['res.users'].sudo().browse(result['result'])

            # Determine the value of allow_mobile_login based on your logic
            allow_mobile_login = user.allow_mobile_login  # Example

            # Add the allow_mobile_login key to the response
            result['allow_mobile_login'] = allow_mobile_login

        return result