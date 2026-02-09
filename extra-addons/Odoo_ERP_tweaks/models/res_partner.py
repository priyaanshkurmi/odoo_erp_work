# -*- coding: utf-8 -*-
from odoo import models, fields, api

class ResPartner(models.Model):
    _inherit = 'res.partner'

    # Helper field to check if the current user has admin rights
    user_is_admin = fields.Boolean(
        string="Is User an Admin",
        compute='_compute_user_is_admin',
        transient=True  # Doesn't store the value in the database
    )

    def _compute_user_is_admin(self):
        """
        Compute if the current user is a member of the 'Administration / Settings' group.
        """
        is_admin = self.env.user.has_group('base.group_system')
        for partner in self:
            partner.user_is_admin = is_admin