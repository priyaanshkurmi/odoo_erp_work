# -*- coding: utf-8 -*-
# from odoo import http


# class QuotationReport(http.Controller):
#     @http.route('/quotation_report/quotation_report', auth='public')
#     def index(self, **kw):
#         return "Hello, world"

#     @http.route('/quotation_report/quotation_report/objects', auth='public')
#     def list(self, **kw):
#         return http.request.render('quotation_report.listing', {
#             'root': '/quotation_report/quotation_report',
#             'objects': http.request.env['quotation_report.quotation_report'].search([]),
#         })

#     @http.route('/quotation_report/quotation_report/objects/<model("quotation_report.quotation_report"):obj>', auth='public')
#     def object(self, obj, **kw):
#         return http.request.render('quotation_report.object', {
#             'object': obj
#         })
