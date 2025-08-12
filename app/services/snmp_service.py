"""
SNMP Service using the high-level API of pysnmp (hlapi) to support
SNMP v1, v2c, and v3.
"""
from pysnmp.hlapi import (
    getCmd, nextCmd, SnmpEngine, CommunityData, UsmUserData,
    UdpTransportTarget, ContextData, ObjectType, ObjectIdentity, bulkCmd
)
from .formatting_service import FormattingService
# SNMPWrapper import'u kaldırıldı - şu an için kullanmıyoruz

# Custom exceptions for specific SNMP errors
class SNMPError(Exception):
    """Base exception for SNMP-related errors."""
    pass

class SNMPTimeoutError(SNMPError):
    """Raised when an SNMP request times out."""
    pass

class SNMPAuthError(SNMPError):
    """Raised for SNMP authentication failures (e.g., wrong community or v3 credentials)."""
    pass

class SNMPNoSuchNameError(SNMPError):
    """Raised when a requested OID does not exist on the target device."""
    pass


class SNMPService:
    """
    A service for handling SNMP operations using pysnmp's high-level API.
    """

    def _perform_snmp_get(self, server, oid_str):
        """
        Internal helper to perform a generic SNMP GET operation.
        Handles authentication, transport, and basic error parsing.
        """
        snmp_engine = SnmpEngine()

        # Determine authentication data based on SNMP version
        if server.snmp_version == '3':
            if not all([server.snmp_username, server.snmp_auth_key, server.snmp_priv_key]):
                raise SNMPError("SNMPv3 requires username, auth key, and priv key.")
            auth_data = UsmUserData(
                server.snmp_username,
                authKey=server.snmp_auth_key,
                privKey=server.snmp_priv_key
                # TODO: Add authProtocol and privProtocol if needed
            )
        else:  # Default to v1/v2c
            auth_data = CommunityData(server.snmp_community, mpModel=1 if server.snmp_version == '2c' else 0)

        # Define transport target
        transport_target = UdpTransportTarget((server.ip_address, server.snmp_port), timeout=5, retries=2)

        # Define the OID to fetch
        oid = ObjectType(ObjectIdentity(oid_str))

        # Execute the GET command
        error_indication, error_status, error_index, var_binds = next(
            getCmd(
                snmp_engine,
                auth_data,
                transport_target,
                ContextData(),
                oid
            )
        )

        # --- Error Handling ---
        if error_indication:
            if 'timeout' in str(error_indication).lower():
                raise SNMPTimeoutError(f"SNMP request timed out for {server.ip_address}: {error_indication}")
            raise SNMPError(f"SNMP transport error for {server.ip_address}: {error_indication}")

        elif error_status:
            error_message = error_status.prettyPrint()
            if 'noSuchName' in error_message or 'noSuchInstance' in error_message:
                raise SNMPNoSuchNameError(
                    f"OID not found on {server.ip_address}: {error_message} at {var_binds[int(error_index)-1] if error_index else '?'}"
                )
            if 'authorizationError' in error_message or 'badValue' in error_message:
                 raise SNMPAuthError(f"SNMP authentication failed for {server.ip_address}: {error_message}")
            raise SNMPError(
                f"SNMP protocol error for {server.ip_address}: {error_message} at {error_index and var_binds[int(error_index)-1][0] or '?'}"
            )

        if not var_binds or len(var_binds) == 0:
            raise SNMPError(f"Received an empty response from {server.ip_address}")

        return str(var_binds[0][1])

    def _perform_snmp_walk(self, server, oid_str):
        """
        Internal helper to perform a classic SNMP WALK using nextCmd.
        This is more compatible than bulkCmd for some devices.
        Returns a list of (oid, value) tuples.
        """
        snmp_engine = SnmpEngine()
        auth_data = self._get_auth_data(server)
        transport_target = UdpTransportTarget((server.ip_address, server.snmp_port), timeout=20, retries=2)

        var_binds_list = []
        # Güvenli ObjectType kullanımı
        current_oid = ObjectType(ObjectIdentity(oid_str))

        while True:
            error_indication, error_status, error_index, var_binds = next(
                nextCmd(
                    snmp_engine,
                    auth_data,
                    transport_target,
                    ContextData(),
                    current_oid,
                    lexicographicMode=True
                )
            )

            if error_indication:
                if 'timeout' in str(error_indication).lower():
                    raise SNMPTimeoutError(f"SNMP walk timed out for {server.ip_address}: {error_indication}")
                raise SNMPError(f"SNMP walk transport error for {server.ip_address}: {error_indication}")
            elif error_status:
                error_message = error_status.prettyPrint()
                # In a walk, noSuchName can mean the end of the walk, which is not a true error.
                if 'noSuchName' in error_message or 'noSuchInstance' in error_message:
                    break # End of MIB view
                raise SNMPError(f"SNMP walk protocol error for {server.ip_address}: {error_message}")

            # var_binds is a list of lists, but nextCmd returns only one varBind
            var_bind = var_binds[0]
            # Güvenli string karşılaştırması - isPrefixOf yerine
            if not str(var_bind[0]).startswith(oid_str):
                break

            var_binds_list.append((str(var_bind[0]), str(var_bind[1])))
            # Yeni current_oid için ObjectType kullan
            current_oid = ObjectType(var_bind[0])

        return var_binds_list

    

    def get_snmp_scalar_value(self, server, oid_str):
        """
        Fetches a single scalar SNMP value for a given OID.
        """
        return self._perform_snmp_get(server, oid_str)

    def collect_and_save_metric(self, server_id, metric_type, oid_str):
        """
        Collects a specific SNMP metric for a server and saves it to the metrics table.
        """
        from ..models import Server, Metric
        from ..extensions import db

        server = Server.query.get(server_id)
        if not server:
            print(f"Server with id {server_id} not found for metric collection.")
            return

        try:
            metric_value = self.get_snmp_scalar_value(server, oid_str)
            new_metric = Metric(
                server_id=server.id,
                metric_type=metric_type,
                value=metric_value
            )
            db.session.add(new_metric)
            db.session.commit()
            print(f"Successfully saved {metric_type} for {server.ip_address}: {metric_value}")
            return new_metric, None
        except (SNMPError, SNMPTimeoutError, SNMPAuthError, SNMPNoSuchNameError) as e:
            db.session.rollback()
            print(f"Failed to collect/save {metric_type} for {server.ip_address}: {e}")
            return None, str(e)
        except Exception as e:
            db.session.rollback()
            print(f"An unexpected error occurred while collecting {metric_type} for {server.ip_address}: {e}")
            return None, str(e)

    

    def get_sys_descr(self, server):
        """
        Fetches the sysDescr (1.3.6.1.2.1.1.1.0) from a given server.

        Args:
            server: A Server model object containing all necessary SNMP parameters.

        Returns:
            The value of the sysDescr OID as a string.

        Raises:
            SNMPTimeoutError: If the request times out.
            SNMPAuthError: If authentication fails.
            SNMPNoSuchNameError: If the sysDescr OID is not found.
            SNMPError: For other SNMP-related errors.
        """
        return self._perform_snmp_get(server, '1.3.6.1.2.1.1.1.0')

    def get_live_template_metrics(self, server):
        """
        Performs a live SNMP query for all metrics in the server's assigned template
        and returns the results without saving them to the database.
        This version queries each metric individually to prevent a single failure
        from affecting all other results.
        """
        if not server.template:
            # This case should be handled by the service layer before calling.
            raise SNMPError("No template assigned to this server.")

        results = {}
        
        # Iterate over each metric in the template
        for metric in server.template.metrics:
            metric_name = metric.name
            oid = metric.oid
            
            # Determine if the metric is a table (needs WALK) or scalar (needs GET)
            is_table_metric = metric.is_table

            try:
                if is_table_metric:
                    # Perform SNMP WALK for table metrics
                    walk_results = self._perform_snmp_walk(server, oid)
                    if walk_results:
                        table_data = []
                        for res_oid, res_val in walk_results:
                            index = res_oid.replace(oid, '').lstrip('.')
                            table_data.append({"index": index, "value": res_val})
                        results[metric_name] = table_data
                    else:
                        results[metric_name] = "No data found via SNMP walk."
                else:
                    # Perform SNMP GET for scalar metrics
                    scalar_value = self._perform_snmp_get(server, oid)
                    results[metric_name] = FormattingService.format_value(metric, scalar_value)

            except (SNMPError, SNMPTimeoutError, SNMPAuthError, SNMPNoSuchNameError) as e:
                # If any SNMP error occurs for this specific metric, record it and continue
                results[metric_name] = f"ERROR: {e}"
            except Exception as e:
                # Catch any other unexpected errors for this metric
                results[metric_name] = f"ERROR: An unexpected error occurred: {e}"
                
        return results

    def _get_auth_data(self, server):
        """Helper to get auth data based on server SNMP version."""
        if server.snmp_version == '3':
            if not all([server.snmp_username, server.snmp_auth_key, server.snmp_priv_key]):
                raise SNMPError("SNMPv3 requires username, auth key, and priv key.")
            return UsmUserData(
                server.snmp_username,
                authKey=server.snmp_auth_key,
                privKey=server.snmp_priv_key
            )
        else:
            return CommunityData(server.snmp_community, mpModel=1 if server.snmp_version == '2c' else 0)

    def collect_template_metrics(self, server_id):
        """
        Collects all metrics defined in the assigned DeviceTemplate for a given server.
        """
        from ..models import Server, Metric, DeviceTemplate, TemplateMetric
        from ..extensions import db

        server = Server.query.get(server_id)
        if not server:
            print(f"Server with id {server_id} not found for metric collection.")
            return

        if not server.template:
            print(f"Server {server.hostname} (ID: {server_id}) has no assigned device template. Skipping metric collection.")
            return

        print(f"Collecting metrics for server {server.hostname} (ID: {server_id}) using template '{server.template.name}'...")

        collected_metrics_count = 0
        for template_metric in server.template.metrics:
            try:
                # Determine if it's a scalar GET or a table WALK
                if template_metric.oid.endswith('.0') and not template_metric.notes and not template_metric.name.lower().endswith('status'): # Simple scalar OID
                    metric_value = self._perform_snmp_get(server, template_metric.oid)
                    new_metric = Metric(
                        server_id=server.id,
                        metric_type=template_metric.name,
                        value=metric_value
                    )
                    db.session.add(new_metric)
                    db.session.commit()
                    print(f"  - Collected {template_metric.name}: {metric_value}")
                    collected_metrics_count += 1
                elif "table" in template_metric.notes.lower() or template_metric.name.lower().endswith('status'): # Likely a table or status OID that needs walk
                    # For table OIDs, we'll perform a walk and store each instance
                    # This is a simplified approach; a more robust solution might parse table data into structured format
                    walk_results = self._perform_snmp_walk(server, template_metric.oid)
                    if walk_results:
                        for oid, value in walk_results:
                            # Store each instance as a separate metric entry
                            # You might want a more sophisticated way to name these metrics
                            metric_name = f"{template_metric.name} ({oid.split('.')[-1]})".replace(' ', '_').replace('(', '').replace(')', '')
                            new_metric = Metric(
                                server_id=server.id,
                                metric_type=metric_name,
                                value=value
                            )
                            db.session.add(new_metric)
                            db.session.commit()
                            print(f"  - Collected {metric_name}: {value}")
                            collected_metrics_count += 1
                    else:
                        print(f"  - No data found for {template_metric.name} (OID: {template_metric.oid}) via SNMP walk.")
                else:
                    # Default to GET for other cases, or if logic is unclear
                    metric_value = self._perform_snmp_get(server, template_metric.oid)
                    new_metric = Metric(
                        server_id=server.id,
                        metric_type=template_metric.name,
                        value=metric_value
                    )
                    db.session.add(new_metric)
                    db.session.commit()
                    print(f"  - Collected {template_metric.name}: {metric_value}")
                    collected_metrics_count += 1

            except (SNMPError, SNMPTimeoutError, SNMPAuthError, SNMPNoSuchNameError) as e:
                db.session.rollback()
                print(f"  - Failed to collect {template_metric.name} for {server.hostname}: {e}")
            except Exception as e:
                db.session.rollback()
                print(f"  - An unexpected error occurred while collecting {template_metric.name} for {server.hostname}: {e}")

        print(f"Finished collecting {collected_metrics_count} metrics for {server.hostname}.")