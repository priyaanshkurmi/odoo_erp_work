# -*- coding: utf-8 -*-
from odoo import fields, models


class SaleOrderLine(models.Model):
    _inherit = 'sale.order.line'

    # Add a related field to get the product's image
    # We use image_128, which is a small thumbnail version of the product image.
    product_image_small = fields.Binary(
        related='product_id.image_128',
        string="Product Image"
    )