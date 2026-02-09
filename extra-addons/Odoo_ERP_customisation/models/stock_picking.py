# -*- coding: utf-8 -*-

from odoo import models, fields, api
from odoo.exceptions import UserError

class RentalStockPicking(models.Model):
    _inherit = 'stock.picking'

    fleet_vehicle_id = fields.Many2many('fleet.vehicle',string="Truck/Vehicle")
    driver_id = fields.Many2many('res.partner',string="Driver")
    helper = fields.Text("Helper")

    total_rental_days = fields.Float("Total Rental Days",compute="_compute_total_days")
    buffer_time = fields.Float("Buffer Time",default=5.0)

    is_packing = fields.Boolean("IS Packing",compute="_compute_is_packing_delivery")
    is_delivery = fields.Boolean("IS Delivery",compute="_compute_is_packing_delivery")

    @api.depends('picking_type_id')
    def _compute_is_packing_delivery(self):
        self.is_delivery=False
        self.is_packing=False
        if self.picking_type_id:
            if self.picking_type_id.code == 'incoming':
                self.is_packing=True
            elif self.picking_type_id.code == 'outgoing':
                self.is_delivery=True


    def _compute_total_days(self):
        self.total_rental_days = 0
        if self.sale_id and self.sale_id.end_time and self.sale_id.start_time:
            total_days = self.sale_id.end_time - self.sale_id.start_time
            self.total_rental_days = total_days.days

    def button_validate(self):
        if not self.fleet_vehicle_id:
            raise UserError("Please Select Vehicles")
        if not self.driver_id:
            raise UserError("Please Select Drivers")
        if not self.helper:
            raise UserError("Please Add Helper Details")
        if not self.user_id:
            raise UserError("Please Select Responsible Person In Additional Info")
        return super(RentalStockPicking,self).button_validate()
    
    @api.onchange('fleet_vehicle_id')
    def onchange_fleet_vehicle_id(self):
        self.driver_id = False
        driver_list = []
        for vehcile in self.fleet_vehicle_id:
            if vehcile.driver_id.id not in driver_list:
                driver_list.append(vehcile.driver_id.id)
        self.driver_id = driver_list
    
    def action_print_delivery_report(self):
        return self.env.ref('delivery_order.action_delivery_order').report_action(self)
    
    #def action_print_packing_report(self):
        #return self.env.ref('picking_list.action_picking_list').report_action(self)