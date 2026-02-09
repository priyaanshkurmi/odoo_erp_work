# -*- coding: utf-8 -*-
{
    'name': 'Odoo ERP tweaks',
    'version': '1.1',
    'summary': 'Makes the order lines in sales orders scrollable without breaking other modules.',
    'description': """
        This module adds a CSS class to the sale order line field to make it scrollable.
        This is the correct, non-destructive method that preserves inheritance from other modules like Sale Rental.
    """,
    'author': 'Neuntech IT Solutions',
    'category': 'Sales',
    'depends': ['sale_management'],
    'data': [
        'views/order_lines.xml',
        'views/res_partner_views.xml',
        'views/custom_view.xml',
        'views/order_lines_views.xml',
        'views/sale_order_views.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'fern_ui_tweaks/static/src/css/style.css',
        ],
    },
    'installable': True,
    'application': False,
    'auto_install': False,
}