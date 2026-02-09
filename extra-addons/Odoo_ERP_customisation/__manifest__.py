# -*- coding: utf-8 -*-
{
    'name': 'Odoo ERP Customisation',

    'author': 'Pranav',

    "license": "OPL-1",

    'version': '0.0.2',

    'category': 'Sales',

    'summary': "",

    'description': """""",
    "depends": ["base_setup", "odoo_sale_rental","sale",'fleet','account','repair','wa_custom_notification','quotation_report',
                'picking_list','delivery_order','invoice_report','purchase','sale_stock','sale_management'],
    "data": [
        'security/ir.model.access.csv',
        'views/product_template_views.xml',
        'views/product_views.xml',
        'views/sale_order_views.xml',
        'views/stock_picking_views.xml',
        'views/res_config_settings_views.xml',
        'views/discount_approval.xml',
        'views/account_move_line.xml',
        'views/cross_hire_views.xml',
        'views/purchase_order_views.xml',
    ],
    "installable": True,
    "auto_install": False,
    "application": True,
    "price": 1,
    "currency": "EUR"
}
