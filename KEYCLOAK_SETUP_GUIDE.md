# Keycloak Setup Guide for RAG Microservice

This guide walks you through setting up Keycloak for the RAG microservice authentication and authorization.

## Prerequisites

- Access to Keycloak Admin Console
- Admin credentials for Keycloak

## Step 1: Create Realm

1. Log in to Keycloak Admin Console
2. Hover over the realm dropdown (top-left)
3. Click "Create Realm"
4. Fill in:
   - **Realm Name**: `supervity-rag`
   - **Display Name**: `Supervity RAG System`
   - **Enabled**: `true`
5. Click "Create"

### Configure Realm Settings

1. Go to **Realm Settings** → **Login**
2. Set:
   - **User Registration**: `OFF` (admins will create users)
   - **Email as username**: `ON`
   - **Login with email**: `ON`
   - **Forgot password**: `ON` (optional)
3. Save

## Step 2: Create Clients

### Client 1: rag-backend (for Backend API)

1. Go to **Clients** → Click "Create client"
2. **General Settings**:
   - **Client ID**: `rag-backend`
   - **Client Protocol**: `openid-connect`
   - **Client authentication**: `ON` (confidential)
3. Click "Next"
4. **Capability config**:
   - **Standard flow**: `ON`
   - **Direct access grants**: `ON`
   - **Service accounts roles**: `ON`
5. Click "Next"
6. **Login settings**:
   - **Valid redirect URIs**: 
     - `http://localhost:8001/*`
     - `http://backend:8000/*`
   - **Valid post logout redirect URIs**: `+`
   - **Web origins**: 
     - `http://localhost:3000`
     - `http://localhost:8001`
   - **Root URL**: `http://localhost:8001`
7. Click "Save"
8. Go to **Credentials** tab
9. Copy the **Client Secret** (you'll need this for config)

### Client 2: rag-frontend (for Frontend UI)

1. Go to **Clients** → Click "Create client"
2. **General Settings**:
   - **Client ID**: `rag-frontend`
   - **Client Protocol**: `openid-connect`
   - **Client authentication**: `OFF` (public)
3. Click "Next"
4. **Capability config**:
   - **Standard flow**: `ON`
   - **Direct access grants**: `ON`
5. Click "Next"
6. **Login settings**:
   - **Valid redirect URIs**: `http://localhost:3000/*`
   - **Valid post logout redirect URIs**: `http://localhost:3000/*`
   - **Web origins**: `http://localhost:3000`
   - **Root URL**: `http://localhost:3000`
7. Click "Save"

## Step 3: Create Realm Roles

1. Go to **Realm roles** → Click "Create role"
2. Create these roles one by one:

| Role Name | Description |
|-----------|-------------|
| `admin` | Full system administrator |
| `project_owner` | Owns and manages projects |
| `agent_owner` | Manages specific agents |
| `agent_user` | Can query agents |
| `viewer` | Read-only access |

For each role:
- Enter **Role name** and **Description**
- Click "Save"

## Step 4: Create Client Roles (Optional)

1. Go to **Clients** → Select `rag-backend`
2. Go to **Roles** tab → Click "Create role"
3. Create:
   - **rag_admin**: Mapped to realm admin
   - **rag_user**: Default for all users

## Step 5: Create Protocol Mappers for Custom Claims

These mappers add custom attributes (projects, agents) to JWT tokens.

### Mapper 1: Projects

1. Go to **Clients** → Select `rag-backend`
2. Go to **Client scopes** tab → Click `rag-backend-dedicated`
3. Click **Add mapper** → **By configuration** → **User Attribute**
4. Fill in:
   - **Name**: `projects`
   - **User Attribute**: `projects`
   - **Token Claim Name**: `projects`
   - **Claim JSON Type**: `String`
   - **Add to ID token**: `ON`
   - **Add to access token**: `ON`
   - **Add to userinfo**: `ON`
   - **Multivalued**: `ON`
5. Click "Save"

### Mapper 2: Agents

1. Repeat same steps as above with:
   - **Name**: `agents`
   - **User Attribute**: `agents`
   - **Token Claim Name**: `agents`
   - **Claim JSON Type**: `String`
   - **Add to ID token**: `ON`
   - **Add to access token**: `ON`
   - **Add to userinfo**: `ON`
   - **Multivalued**: `ON`
2. Click "Save"

## Step 6: Create Test Users

### User 1: Admin

1. Go to **Users** → Click "Create new user"
2. Fill in:
   - **Username**: `admin@supervity.com`
   - **Email**: `admin@supervity.com`
   - **Email verified**: `ON`
   - **First name**: `Admin`
   - **Last name**: `User`
   - **Enabled**: `ON`
3. Click "Create"
4. Go to **Credentials** tab → Click "Set password"
   - **Password**: (choose a password)
   - **Temporary**: `OFF`
   - Click "Save"
5. Go to **Role mappings** tab
   - Click "Assign role"
   - Select `admin`
   - Click "Assign"
6. Go to **Attributes** tab
   - Click "Add attribute"
   - **Key**: `projects`, **Value**: `*`
   - Click "Add attribute"
   - **Key**: `agents`, **Value**: `*`
   - Click "Save"

### User 2: Project Owner

1. Create user with email: `owner@supervity.com`
2. Set password (temporary: OFF)
3. Assign role: `project_owner`
4. Add attributes:
   - `projects`: `supervity_corp` (click Add, then add another: `demo_project`)
   - `agents`: `supervity_corp:*` (click Add, then add another: `demo_project:*`)

### User 3: Agent Owner

1. Create user with email: `agent_owner@supervity.com`
2. Set password (temporary: OFF)
3. Assign role: `agent_owner`
4. Add attributes:
   - `projects`: `supervity_corp`
   - `agents`: `supervity_corp:agent_sales_bot`

### User 4: Agent User

1. Create user with email: `user@supervity.com`
2. Set password (temporary: OFF)
3. Assign role: `agent_user`
4. Add attributes:
   - `projects`: `supervity_corp`
   - `agents`: `supervity_corp:agent_sales_bot`

### User 5: Viewer

1. Create user with email: `viewer@supervity.com`
2. Set password (temporary: OFF)
3. Assign role: `viewer`
4. Add attributes:
   - `projects`: `supervity_corp`
   - `agents`: `supervity_corp:agent_sales_bot`

## Step 7: Configure Token Settings

1. Go to **Realm settings** → **Tokens**
2. Recommended settings:
   - **Access Token Lifespan**: `15 minutes`
   - **Access Token Lifespan For Implicit Flow**: `15 minutes`
   - **Client login timeout**: `15 minutes`
   - **Refresh Token Max Reuse**: `0`
   - **Refresh Token Lifespan**: `1 day`
   - **SSO Session Idle**: `30 minutes`
   - **SSO Session Max**: `10 hours`
3. Click "Save"

## Step 8: Test Authentication

### Get Token with Password Grant (for testing)

```bash
# Get token for admin user
curl -X POST "http://localhost:8080/realms/supervity-rag/protocol/openid-connect/token" \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "client_id=rag-backend" \
  -d "client_secret=YOUR_CLIENT_SECRET" \
  -d "grant_type=password" \
  -d "username=admin@supervity.com" \
  -d "password=YOUR_PASSWORD" \
  | jq .
```

You should get a response with:
- `access_token`: JWT token to use in API requests
- `refresh_token`: Token to get new access token
- `expires_in`: Token expiration time

### Decode Token to Verify Claims

```bash
# Copy access_token from above and decode it at https://jwt.io
# Or use this command (requires jq):
echo "YOUR_ACCESS_TOKEN" | cut -d. -f2 | base64 -d | jq .
```

Verify the token contains:
- `email`: User's email
- `realm_access.roles`: Array of roles
- `projects`: Array of project IDs
- `agents`: Array of agent IDs

## Step 9: Update Backend Configuration

1. Copy the client secret from Step 2
2. Update `config.yaml`:
```yaml
environments:
  development:
    keycloak:
      server_url: http://localhost:8080
      realm: supervity-rag
      client_id: rag-backend
      client_secret: ""  # Leave empty, set via env var
```

3. Update `.env` or `deployment/prod.example.env`:
```bash
KEYCLOAK_SERVER_URL=http://localhost:8080
KEYCLOAK_REALM=supervity-rag
KEYCLOAK_CLIENT_ID=rag-backend
KEYCLOAK_CLIENT_SECRET=your-actual-client-secret-here
KEYCLOAK_VERIFY_SSL=false
```

4. Restart backend:
```bash
make down
make up
```

## Troubleshooting

### Can't access Keycloak Admin Console
- Ensure Keycloak is running: `docker ps | grep keycloak`
- Check URL: Usually `http://localhost:8080`
- Verify admin credentials

### Token validation fails
- Check client secret matches in config
- Verify realm name is correct
- Check Keycloak is accessible from backend container
- Review backend logs: `docker-compose logs backend`

### User can't login
- Verify email is verified
- Check user is enabled
- Verify password is set (not temporary)
- Check role is assigned

### Custom attributes not in token
- Verify protocol mappers are created
- Check mappers are added to correct client scope
- Ensure "Add to access token" is ON
- Try logging out and back in

### CORS errors from frontend
- Add frontend URL to Web Origins in client settings
- Verify Valid Redirect URIs includes frontend URL
- Check frontend is using correct Keycloak URL

## Security Best Practices

1. **Production Settings**:
   - Enable SSL/TLS (HTTPS)
   - Use strong client secrets (32+ random characters)
   - Set appropriate token expiration times
   - Enable refresh token rotation

2. **User Management**:
   - Disable user registration
   - Require email verification
   - Enforce strong password policies
   - Enable MFA for admin accounts

3. **Network Security**:
   - Keep Keycloak behind firewall
   - Use private networks for backend-Keycloak communication
   - Enable rate limiting
   - Monitor failed login attempts

4. **Secrets Management**:
   - Never commit secrets to git
   - Use environment variables
   - Rotate secrets regularly
   - Use secret management tools (Vault, etc.)

## Next Steps

After Keycloak setup is complete:
1. Backend will automatically validate tokens
2. Test each user role with different endpoints
3. Implement frontend Keycloak integration
4. Monitor authentication logs

## Reference

- [Keycloak Documentation](https://www.keycloak.org/documentation)
- [OpenID Connect Spec](https://openid.net/connect/)
- [JWT.io - Token Debugger](https://jwt.io)



