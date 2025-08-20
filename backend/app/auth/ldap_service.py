import ldap3
from ldap3 import Server, Connection, ALL, SUBTREE
from typing import Optional, Dict, Any, List
import logging
from datetime import datetime, timedelta

from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger("app.auth.ldap")


class LDAPConnectionError(Exception):
    """LDAP connection error"""
    pass


class LDAPAuthenticationError(Exception):
    """LDAP authentication error"""
    pass


class LDAPUserNotFoundError(Exception):
    """LDAP user not found error"""
    pass


class LDAPService:
    """LDAP authentication and user management service"""
    
    def __init__(self):
        self.server_uri = f"{'ldaps' if settings.LDAP_USE_SSL else 'ldap'}://{settings.LDAP_SERVER}:{settings.LDAP_PORT}"
        self.base_dn = settings.LDAP_BASE_DN
        self.bind_dn = settings.LDAP_BIND_DN
        self.bind_password = settings.LDAP_BIND_PASSWORD
        self.user_search_base = settings.LDAP_USER_SEARCH_BASE
        self.user_search_filter = settings.LDAP_USER_SEARCH_FILTER
        self.group_search_base = settings.LDAP_GROUP_SEARCH_BASE
        self.group_search_filter = settings.LDAP_GROUP_SEARCH_FILTER
        self.timeout = settings.LDAP_TIMEOUT
        
        logger.info(f"LDAP service initialized with server: {self.server_uri}")
    
    def _get_server(self) -> Server:
        """Get LDAP server instance"""
        try:
            server = Server(
                host=settings.LDAP_SERVER,
                port=settings.LDAP_PORT,
                use_ssl=settings.LDAP_USE_SSL,
                get_info=ALL,
                connect_timeout=self.timeout
            )
            return server
        except Exception as e:
            logger.error(f"Failed to create LDAP server: {e}")
            raise LDAPConnectionError(f"Failed to create LDAP server: {e}")
    
    def _get_connection(self, user_dn: Optional[str] = None, password: Optional[str] = None) -> Connection:
        """Get LDAP connection"""
        server = self._get_server()
        
        try:
            if user_dn and password:
                # User authentication connection
                conn = Connection(
                    server,
                    user=user_dn,
                    password=password,
                    auto_bind=True,
                    receive_timeout=self.timeout
                )
            else:
                # Service account connection
                conn = Connection(
                    server,
                    user=self.bind_dn,
                    password=self.bind_password,
                    auto_bind=True,
                    receive_timeout=self.timeout
                )
            
            logger.debug(f"LDAP connection established: {conn.bound}")
            return conn
            
        except ldap3.core.exceptions.LDAPException as e:
            logger.error(f"LDAP connection failed: {e}")
            raise LDAPConnectionError(f"LDAP connection failed: {e}")
        except Exception as e:
            logger.error(f"Unexpected error during LDAP connection: {e}")
            raise LDAPConnectionError(f"Unexpected error during LDAP connection: {e}")
    
    def test_connection(self) -> bool:
        """Test LDAP connection"""
        try:
            conn = self._get_connection()
            conn.unbind()
            logger.info("LDAP connection test successful")
            return True
        except Exception as e:
            logger.error(f"LDAP connection test failed: {e}")
            return False
    
    def authenticate_user(self, username: str, password: str) -> Dict[str, Any]:
        """Authenticate user against LDAP"""
        logger.info(f"Attempting LDAP authentication for user: {username}")
        
        try:
            # First, find the user DN
            user_dn = self._find_user_dn(username)
            if not user_dn:
                logger.warning(f"User not found in LDAP: {username}")
                raise LDAPUserNotFoundError(f"User not found: {username}")
            
            # Try to bind with user credentials
            try:
                conn = self._get_connection(user_dn, password)
                conn.unbind()
                logger.info(f"LDAP authentication successful for user: {username}")
            except LDAPConnectionError:
                logger.warning(f"LDAP authentication failed for user: {username}")
                raise LDAPAuthenticationError("Invalid credentials")
            
            # Get user details
            user_data = self.get_user_details(username)
            logger.info(f"Retrieved user details for: {username}")
            
            return user_data
            
        except (LDAPUserNotFoundError, LDAPAuthenticationError):
            raise
        except Exception as e:
            logger.error(f"Unexpected error during authentication: {e}")
            raise LDAPAuthenticationError(f"Authentication error: {e}")
    
    def _find_user_dn(self, username: str) -> Optional[str]:
        """Find user DN by username"""
        try:
            conn = self._get_connection()
            
            search_filter = self.user_search_filter.format(username=username)
            
            conn.search(
                search_base=self.user_search_base,
                search_filter=search_filter,
                search_scope=SUBTREE,
                attributes=['dn']
            )
            
            if conn.entries:
                user_dn = str(conn.entries[0].entry_dn)
                logger.debug(f"Found user DN: {user_dn}")
                conn.unbind()
                return user_dn
            
            conn.unbind()
            return None
            
        except Exception as e:
            logger.error(f"Error finding user DN: {e}")
            return None
    
    def get_user_details(self, username: str) -> Dict[str, Any]:
        """Get detailed user information from LDAP"""
        try:
            conn = self._get_connection()
            
            search_filter = self.user_search_filter.format(username=username)
            
            # Define attributes to retrieve
            attributes = [
                'cn', 'sn', 'givenName', 'displayName', 'mail', 'telephoneNumber',
                'department', 'title', 'description', 'memberOf', 'dn',
                'userAccountControl', 'whenCreated', 'whenChanged', 'lastLogon'
            ]
            
            conn.search(
                search_base=self.user_search_base,
                search_filter=search_filter,
                search_scope=SUBTREE,
                attributes=attributes
            )
            
            if not conn.entries:
                conn.unbind()
                raise LDAPUserNotFoundError(f"User not found: {username}")
            
            entry = conn.entries[0]
            
            # Extract user data
            user_data = {
                'username': username,
                'dn': str(entry.entry_dn),
                'full_name': self._get_attribute_value(entry, 'displayName') or 
                           f"{self._get_attribute_value(entry, 'givenName', '')} {self._get_attribute_value(entry, 'sn', '')}".strip(),
                'email': self._get_attribute_value(entry, 'mail'),
                'phone': self._get_attribute_value(entry, 'telephoneNumber'),
                'department': self._get_attribute_value(entry, 'department'),
                'position': self._get_attribute_value(entry, 'title'),
                'description': self._get_attribute_value(entry, 'description'),
                'groups': self._get_user_groups(username),
                'created_at': self._get_attribute_value(entry, 'whenCreated'),
                'updated_at': self._get_attribute_value(entry, 'whenChanged'),
                'last_logon': self._get_attribute_value(entry, 'lastLogon')
            }
            
            conn.unbind()
            logger.debug(f"Retrieved user details: {user_data['username']}")
            
            return user_data
            
        except LDAPUserNotFoundError:
            raise
        except Exception as e:
            logger.error(f"Error getting user details: {e}")
            raise LDAPConnectionError(f"Error getting user details: {e}")
    
    def _get_attribute_value(self, entry, attribute: str, default: Any = None) -> Any:
        """Get attribute value from LDAP entry"""
        try:
            if hasattr(entry, attribute):
                value = getattr(entry, attribute).value
                if isinstance(value, list) and len(value) == 1:
                    return value[0]
                return value
            return default
        except Exception:
            return default
    
    def _get_user_groups(self, username: str) -> List[str]:
        """Get user group memberships"""
        try:
            conn = self._get_connection()
            
            # First get user DN
            user_dn = self._find_user_dn(username)
            if not user_dn:
                return []
            
            # Search for groups where user is a member
            search_filter = self.group_search_filter.format(user_dn=user_dn)
            
            conn.search(
                search_base=self.group_search_base,
                search_filter=search_filter,
                search_scope=SUBTREE,
                attributes=['cn', 'description']
            )
            
            groups = []
            for entry in conn.entries:
                group_name = self._get_attribute_value(entry, 'cn')
                if group_name:
                    groups.append(group_name)
            
            conn.unbind()
            logger.debug(f"Found {len(groups)} groups for user: {username}")
            
            return groups
            
        except Exception as e:
            logger.error(f"Error getting user groups: {e}")
            return []
    
    def search_users(self, search_term: str, limit: int = 50) -> List[Dict[str, Any]]:
        """Search for users in LDAP"""
        try:
            conn = self._get_connection()
            
            # Create search filter for multiple attributes
            search_filter = f"(|(cn=*{search_term}*)(mail=*{search_term}*)(sAMAccountName=*{search_term}*))"
            
            attributes = ['sAMAccountName', 'cn', 'displayName', 'mail', 'department', 'title']
            
            conn.search(
                search_base=self.user_search_base,
                search_filter=search_filter,
                search_scope=SUBTREE,
                attributes=attributes,
                size_limit=limit
            )
            
            users = []
            for entry in conn.entries:
                user_data = {
                    'username': self._get_attribute_value(entry, 'sAMAccountName'),
                    'full_name': self._get_attribute_value(entry, 'displayName') or self._get_attribute_value(entry, 'cn'),
                    'email': self._get_attribute_value(entry, 'mail'),
                    'department': self._get_attribute_value(entry, 'department'),
                    'position': self._get_attribute_value(entry, 'title')
                }
                users.append(user_data)
            
            conn.unbind()
            logger.info(f"Found {len(users)} users matching search term: {search_term}")
            
            return users
            
        except Exception as e:
            logger.error(f"Error searching users: {e}")
            return []
    
    def get_user_groups_detailed(self, username: str) -> List[Dict[str, Any]]:
        """Get detailed group information for user"""
        try:
            conn = self._get_connection()
            
            user_dn = self._find_user_dn(username)
            if not user_dn:
                return []
            
            search_filter = self.group_search_filter.format(user_dn=user_dn)
            
            conn.search(
                search_base=self.group_search_base,
                search_filter=search_filter,
                search_scope=SUBTREE,
                attributes=['cn', 'description', 'dn', 'whenCreated']
            )
            
            groups = []
            for entry in conn.entries:
                group_data = {
                    'name': self._get_attribute_value(entry, 'cn'),
                    'description': self._get_attribute_value(entry, 'description'),
                    'dn': str(entry.entry_dn),
                    'created_at': self._get_attribute_value(entry, 'whenCreated')
                }
                groups.append(group_data)
            
            conn.unbind()
            return groups
            
        except Exception as e:
            logger.error(f"Error getting detailed user groups: {e}")
            return []


# Global LDAP service instance
ldap_service = LDAPService()