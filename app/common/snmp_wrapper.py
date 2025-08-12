from pysnmp.hlapi.asyncio import *

class SNMPWrapper:
    async def safe_get(self, auth_data, ip_address, oid, port=161, timeout=1, retries=2):
        """
        Safely sends a single SNMP GET request.
        """
        errorIndication, errorStatus, errorIndex, varBinds = await getCmd(
            SnmpEngine(),
            auth_data,
            UdpTransportTarget((ip_address, port), timeout=timeout, retries=retries),
            ContextData(),
            ObjectType(ObjectIdentity(oid))
        )
        return errorIndication, errorStatus, errorIndex, varBinds

    async def safe_walk(self, auth_data, ip_address, oid, port=161, timeout=1, retries=2):
        """
        Safely sends an SNMP WALK request.
        First tries with ObjectType, and if it fails, falls back to simple string comparison.
        """
        results = []
        try:
            # Method 1: Standard and Robust Approach
            async for (errorIndication, errorStatus, errorIndex, varBinds) in nextCmd(
                SnmpEngine(),
                auth_data,
                UdpTransportTarget((ip_address, port), timeout=timeout, retries=retries),
                ContextData(),
                ObjectType(ObjectIdentity(oid)),
                lexicographicMode=False
            ):
                if errorIndication or errorStatus:
                    # If there's an error, switch to the fallback method
                    return await self._fallback_walk(auth_data, ip_address, oid, port, timeout, retries)
                # Safe string comparison to prevent isPrefixOf error
                if not str(varBinds[0][0]).startswith(oid):
                    break
                results.extend(varBinds)
            return results
        except Exception:
            # If any unexpected error occurs, switch to the fallback method
            return await self._fallback_walk(auth_data, ip_address, oid, port, timeout, retries)

    async def _fallback_walk(self, auth_data, ip_address, oid, port, timeout, retries):
        """
        A safe, string-based WALK method to guard against isPrefixOf errors.
        """
        results = []
        current_oid = oid
        while True:
            errorIndication, errorStatus, errorIndex, varBinds = await nextCmd(
                SnmpEngine(),
                auth_data,
                UdpTransportTarget((ip_address, port), timeout=timeout, retries=retries),
                ContextData(),
                ObjectType(ObjectIdentity(current_oid))
            )
            if errorIndication or errorStatus or not varBinds:
                break
            var_bind = varBinds[0]
            # Safe string comparison instead of isPrefixOf
            if not str(var_bind[0]).startswith(oid):
                break
            results.append(var_bind)
            current_oid = var_bind[0]
        return results

# A single instance to be used throughout the project (singleton pattern)
snmp_wrapper = SNMPWrapper() 