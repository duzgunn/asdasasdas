"""Server Service."""
from datetime import datetime
from ..models.server import Server
from ..extensions import db

from sqlalchemy.exc import IntegrityError

class ServerService:

    @staticmethod
    def get_all_servers(include_deleted=False):
        """Gets all servers, optionally including soft-deleted ones."""
        query = Server.query
        if not include_deleted:
            query = query.filter(Server.deleted_at.is_(None))
        return query.all()

    @staticmethod
    def get_server_by_id(server_id, include_deleted=False):
        """Gets a server by its ID, optionally including a soft-deleted one."""
        query = Server.query
        if not include_deleted:
            query = query.filter(Server.deleted_at.is_(None))
        return query.filter_by(id=server_id).first()

    def create_server(self, data):
        """Creates a new server and handles potential unique constraint errors."""
        new_server = Server(
            hostname=data.get('hostname'),
            ip_address=data.get('ip_address'),
            snmp_version=data.get('snmp_version'),
            snmp_port=data.get('snmp_port'),
            snmp_community=data.get('snmp_community'),
        )
        db.session.add(new_server)
        try:
            db.session.commit()
            return new_server, None
        except IntegrityError as e:
            db.session.rollback()
            if 'servers_hostname_key' in str(e.orig):
                return None, f"Server with hostname '{data.get('hostname')}' already exists."
            if 'servers_ip_address_key' in str(e.orig):
                return None, f"Server with IP address '{data.get('ip_address')}' already exists."
            return None, "A database integrity error occurred."

    def update_server(self, server_id, data):
        server = self.get_server_by_id(server_id)
        if not server:
            return None, "Server not found"

        for key, value in data.items():
            if hasattr(server, key):
                setattr(server, key, value)
        
        db.session.commit()
        return server, None

    def delete_server(self, server_id):
        """Soft deletes a server by setting the deleted_at timestamp."""
        server = self.get_server_by_id(server_id)
        if not server:
            return None, "Server not found"
        
        server.deleted_at = datetime.utcnow()
        db.session.commit()
        return server, None

    def restore_server(self, server_id):
        """Restores a soft-deleted server by setting deleted_at to None."""
        server = self.get_server_by_id(server_id, include_deleted=True)
        if not server:
            return None, "Server not found"
        
        if not server.deleted_at:
            return None, "Server is not deleted"

        server.deleted_at = None
        db.session.commit()
        return server, None

    def force_delete_server(self, server_id):
        """Permanently deletes a server from the database."""
        server = self.get_server_by_id(server_id, include_deleted=True)
        if not server:
            return None, "Server not found"
            
        db.session.delete(server)
        db.session.commit()
        return True, None

    def assign_template_to_server(self, server_id, template_id):
        """Assigns a device template to a server."""
        from ..models.template import DeviceTemplate

        server = self.get_server_by_id(server_id)
        if not server:
            return None, "Server not found"

        template = DeviceTemplate.query.get(template_id)
        if not template:
            return None, "Template not found"

        server.template_id = template.id
        db.session.commit()
        return server, None

    def check_live_metrics(self, server_id):
        """
        Gets live SNMP metrics for a server based on its assigned template.
        """
        from .snmp_service import SNMPService, SNMPError

        server = self.get_server_by_id(server_id)
        if not server:
            return None, "Server not found"

        if not server.template:
            return None, "Server does not have an assigned template"

        snmp_service = SNMPService()
        try:
            live_metrics = snmp_service.get_live_template_metrics(server)
            return live_metrics, None
        except SNMPError as e:
            return None, f"An SNMP error occurred: {e}"
        except Exception as e:
            # Catch any other unexpected errors
            return None, f"An unexpected error occurred: {e}"
