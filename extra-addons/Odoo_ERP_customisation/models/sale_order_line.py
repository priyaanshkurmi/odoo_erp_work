# -*- coding: utf-8 -*-

from odoo import api, fields, models
import logging

# This creates a logger that will write to your Odoo log file
_logger = logging.getLogger(__name__)


class SaleOrderLine(models.Model):

    _inherit = "sale.order.line"

    prorated_tax = fields.Monetary(
        compute='_compute_prorated_tax', 
        string='Prorated Tax',
        store=True,
        precompute=True,
    )

    discount_total = fields.Monetary(
        compute="_compute_amount",
        string="Discount Subtotal",
        store=True,
        precompute=True,
    )
    product_available_qty = fields.Float(
        related='product_id.qty_available', string='Available Qty')
    product_forcasted_qty = fields.Float(
        related='product_id.virtual_available', string='Forcasted Qty')
    

    # --- START: DEFINITIVE PRICE OVERRIDE ---
    # This method is more reliable than an onchange. It directly intercepts
    # the function Odoo uses to get the price from a pricelist.
    def _get_display_price(self):
        # If the product is a rental, we want to preserve the price that was
        # set when the product was first added. We do this by returning the
        # current price_unit, which stops Odoo from looking up a new one.
        if self.product_id and self.product_id.rental_ok:
            _logger.info(f"RENTAL OVERRIDE: Preserving price for '{self.product_id.name}' at {self.price_unit}")
            return self.price_unit

        # If it's a normal product, let the original Odoo logic run.
        _logger.info(f"NORMAL PRODUCT: Product '{self.product_id.name if self.product_id else 'None'}' calling original price logic.")
        return super(SaleOrderLine, self)._get_display_price()
    # --- END: DEFINITIVE PRICE OVERRIDE ---



    
    def _update_discount_display_fields(self):
        for line in self:
            line.discount_total = 0
            if not line.discount:
                continue
            price = line.price_unit
            taxes = line.tax_id.compute_all(
                price,
                line.order_id.currency_id,
                line.product_uom_qty,
                product=line.product_id,
                partner=line.order_id.partner_shipping_id,
            )

            price_total_no_discount = taxes["total_excluded"]
            discount_total = price_total_no_discount - line.price_subtotal
            line.update(
                {
                    "discount_total": discount_total,
                }
            )

    @api.depends("product_uom_qty", "discount", "price_unit", "tax_id")
    def _compute_amount(self):
        res = super(SaleOrderLine, self)._compute_amount()
        self._update_discount_display_fields()
        return res

    @api.depends("product_uom_qty", "discount", "price_unit", "tax_id", "order_id.discount_total")
    def _compute_prorated_tax(self):
        order = self.order_id
        discount_product_id = self.env.company.sale_discount_product_id.id
        discount_line = order.order_line.filtered(lambda l: l.product_id.id == discount_product_id)

        # Total tax reduction from the discount line
        total_tax_reduction =  abs(sum(line.price_tax for line in discount_line))

        # Sum of all taxes excluding the discount line
        total_tax_before_discount =  abs(sum(line.price_tax for line in order.order_line if line.product_id.id != discount_product_id))

        for line in order.order_line:
            if line.product_id.id != discount_product_id and total_tax_before_discount:
                prorated_reduction = (line.price_tax / total_tax_before_discount) * total_tax_reduction
                prorated_tax = line.price_tax -  abs(prorated_reduction)
                line.prorated_tax = prorated_tax


