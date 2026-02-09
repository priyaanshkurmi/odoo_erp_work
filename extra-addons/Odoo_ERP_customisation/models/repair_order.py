# -*- coding: utf-8 -*-

from odoo import models, api

class RepairOrder(models.Model):

    _inherit = "repair.order"

    @api.model_create_multi
    def create(self,vals_list):
        res = super(RepairOrder,self).create(vals_list)
        stock_manager = self.env.ref("stock.group_stock_manager").users
        if res.user_id not in stock_manager:
            stock_manager |= res.user_id
        for user in stock_manager:
            self.env['user.push.notification'].create_user_notification(
                    user=user,name="Repair Order",description="Repair Order %s Created" %(res.name),res_model="repair.order",res_id=res.id)
        return res