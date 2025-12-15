# app/core/auth.py
import logging
from typing import List, Optional, Set
from functools import lru_cache

import httpx
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from jose import jwt, JWTError, jwk

from .config_loader import config_loader

logger = logging.getLogger(__name__)
security = HTTPBearer()


class KeycloakConfig:
    """Keycloak configuration from config.yaml and environment."""
    
    def __init__(self):
        self.server_url: str = config_loader.get("keycloak.server_url")
        self.realm: str = config_loader.get("keycloak.realm")
        self.client_id: str = config_loader.get("keycloak.client_id")
        self.client_secret: str = config_loader.get("keycloak.client_secret", "")
        self.verify_ssl: bool = config_loader.get("keycloak.verify_ssl", True)
        
        if not all([self.server_url, self.realm, self.client_id]):
            raise ValueError("Keycloak configuration incomplete in config.yaml")
    
    @property
    def realm_url(self) -> str:
        """Base URL for realm endpoints."""
        return f"{self.server_url}/realms/{self.realm}"
    
    @property
    def certs_url(self) -> str:
        """URL to get public keys for token verification."""
        return f"{self.realm_url}/protocol/openid-connect/certs"
    
    @property
    def token_url(self) -> str:
        """URL for token endpoint."""
        return f"{self.realm_url}/protocol/openid-connect/token"
    
    @property
    def userinfo_url(self) -> str:
        """URL for userinfo endpoint."""
        return f"{self.realm_url}/protocol/openid-connect/userinfo"


@lru_cache()
def get_keycloak_config() -> KeycloakConfig:
    """Get cached Keycloak configuration."""
    return KeycloakConfig()


class TokenData:
    """Parsed and validated JWT token data."""
    
    def __init__(self, token_payload: dict):
        # Standard claims
        self.user_id: str = token_payload.get("sub", "")
        self.email: str = token_payload.get("email", "")
        self.username: str = token_payload.get("preferred_username", "")
        self.email_verified: bool = token_payload.get("email_verified", False)
        
        # Roles
        realm_access = token_payload.get("realm_access", {})
        self.realm_roles: List[str] = realm_access.get("roles", [])
        
        resource_access = token_payload.get("resource_access", {})
        client_access = resource_access.get("rag-backend", {})
        self.client_roles: List[str] = client_access.get("roles", [])
        
        # All roles combined
        self.roles: Set[str] = set(self.realm_roles + self.client_roles)
        
        # Custom claims for multi-tenancy
        projects_claim = token_payload.get("projects", [])
        self.projects: List[str] = projects_claim if isinstance(projects_claim, list) else [projects_claim] if projects_claim else []
        
        agents_claim = token_payload.get("agents", [])
        self.agents: List[str] = agents_claim if isinstance(agents_claim, list) else [agents_claim] if agents_claim else []
        
        # Token metadata
        self.exp: int = token_payload.get("exp", 0)
        self.iat: int = token_payload.get("iat", 0)
    
    def is_admin(self) -> bool:
        """Check if user has admin role."""
        return "admin" in self.roles or "rag_admin" in self.roles
    
    def has_role(self, role: str) -> bool:
        """Check if user has specific role."""
        return role in self.roles
    
    def has_any_role(self, roles: List[str]) -> bool:
        """Check if user has any of the specified roles."""
        return any(role in self.roles for role in roles)
    
    def has_project_access(self, project_id: str) -> bool:
        """Check if user has access to project."""
        if self.is_admin():
            return True
        return project_id in self.projects or "*" in self.projects
    
    def has_agent_access(self, project_id: str, agent_id: str) -> bool:
        """Check if user has access to specific agent."""
        if self.is_admin():
            return True
        
        # Check for wildcard access to all agents in project
        wildcard = f"{project_id}:*"
        if wildcard in self.agents or "*" in self.agents:
            return True
        
        # Check for specific agent access
        agent_full_id = f"{project_id}:{agent_id}"
        return agent_full_id in self.agents


# Cache for Keycloak public keys (refreshed periodically)
_public_keys_cache: Optional[dict] = None


async def get_public_keys() -> dict:
    """Get and cache public keys from Keycloak."""
    global _public_keys_cache
    
    if _public_keys_cache is not None:
        return _public_keys_cache
    
    config = get_keycloak_config()
    
    try:
        async with httpx.AsyncClient(verify=config.verify_ssl) as client:
            response = await client.get(config.certs_url, timeout=10.0)
            response.raise_for_status()
            keys_data = response.json()
            
            # Convert to format expected by python-jose
            _public_keys_cache = {
                key["kid"]: jwk.construct(key)
                for key in keys_data.get("keys", [])
            }
            
            logger.info(f"Loaded {len(_public_keys_cache)} public keys from Keycloak")
            return _public_keys_cache
            
    except Exception as e:
        logger.error(f"Failed to get public keys from Keycloak: {e}")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Authentication service unavailable"
        )


async def verify_token(
    credentials: HTTPAuthorizationCredentials = Depends(security)
) -> TokenData:
    """
    Verify JWT token from Keycloak and return parsed token data.
    
    Raises:
        HTTPException: 401 if token is invalid or expired
    """
    token = credentials.credentials
    config = get_keycloak_config()
    
    try:
        # Get token header to find key ID
        header = jwt.get_unverified_header(token)
        kid = header.get("kid")
        
        if not kid:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token: no key ID"
            )
        
        # Get public keys
        public_keys = await get_public_keys()
        
        if kid not in public_keys:
            # Refresh keys cache and try again
            global _public_keys_cache
            _public_keys_cache = None
            public_keys = await get_public_keys()
            
            if kid not in public_keys:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Invalid token: unknown key ID"
                )
        
        # Verify and decode token
        public_key = public_keys[kid]
        payload = jwt.decode(
            token,
            public_key,
            algorithms=["RS256"],
            audience=config.client_id,
            options={
                "verify_signature": True,
                "verify_aud": True,
                "verify_exp": True
            }
        )
        
        token_data = TokenData(payload)
        logger.debug(f"Token verified for user: {token_data.email}")
        return token_data
        
    except JWTError as e:
        logger.warning(f"JWT verification failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Invalid authentication credentials: {str(e)}",
            headers={"WWW-Authenticate": "Bearer"}
        )
    except Exception as e:
        logger.error(f"Token verification error: {e}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication failed",
            headers={"WWW-Authenticate": "Bearer"}
        )


def require_roles(required_roles: List[str]):
    """
    Dependency factory to require specific roles.
    
    Usage:
        @router.get("/admin")
        async def admin_endpoint(
            token_data: TokenData = Depends(require_roles(["admin"]))
        ):
            ...
    """
    async def check_roles(token_data: TokenData = Depends(verify_token)) -> TokenData:
        if not token_data.has_any_role(required_roles):
            logger.warning(
                f"User {token_data.email} lacks required roles: {required_roles}"
            )
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Insufficient permissions. Required roles: {required_roles}"
            )
        return token_data
    
    return check_roles


def require_project_access():
    """
    Dependency factory to require access to a specific project.
    
    Usage:
        @router.post("/projects/{project_id}/action")
        async def project_action(
            project_id: str,
            token_data: TokenData = Depends(require_project_access())
        ):
            ...
    """
    async def check_access(
        project_id: str,
        token_data: TokenData = Depends(verify_token)
    ) -> TokenData:
        if not token_data.has_project_access(project_id):
            logger.warning(
                f"User {token_data.email} denied access to project: {project_id}"
            )
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Access denied to project: {project_id}"
            )
        return token_data
    
    return check_access


def require_agent_access():
    """
    Dependency factory to require access to a specific agent.
    
    Usage:
        @router.post("/ingest")
        async def ingest(
            project_id: str = Form(...),
            agent_id: str = Form(...),
            token_data: TokenData = Depends(require_agent_access())
        ):
            # Validates access to project_id and agent_id from form
            ...
    """
    async def check_access(
        project_id: str,
        agent_id: str,
        token_data: TokenData = Depends(verify_token)
    ) -> TokenData:
        # First check project access
        if not token_data.has_project_access(project_id):
            logger.warning(
                f"User {token_data.email} denied access to project: {project_id}"
            )
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Access denied to project: {project_id}"
            )
        
        # Then check agent access
        if not token_data.has_agent_access(project_id, agent_id):
            logger.warning(
                f"User {token_data.email} denied access to agent: {agent_id}"
            )
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Access denied to agent: {agent_id} in project: {project_id}"
            )
        
        return token_data
    
    return check_access


# Optional: For endpoints that allow both authenticated and anonymous access
async def optional_auth(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(
        HTTPBearer(auto_error=False)
    )
) -> Optional[TokenData]:
    """
    Optional authentication - returns TokenData if valid token provided,
    None if no token or invalid token.
    """
    if not credentials:
        return None
    
    try:
        return await verify_token(credentials)
    except HTTPException:
        return None



