# User Management Phase

## Purpose

This document outlines the detailed plan for implementing secure user login and authorization in the Nyxo Backend API. It captures the requirements, design decisions, and step-by-step implementation tasks. This plan can be referenced or updated as needed.

## Scope and Objectives

- Remove public signup endpoint: user accounts are provisioned by administrators.
- Leverage the existing user table schema without modifications.
- Implement JWT-based authentication for login and protect all subsequent API and WebSocket calls.
- Centralize token validation using FastAPI dependencies (middleware-equivalent).

## Requirements

1. **Admin Provisioning**
   - Users must be created out-of-band by an administrator; no public signup.
2. **User Schema**
   - Existing SQLite `users` table includes fields: `id` (user_id), `username`, `password_hash`, `schema`, `role`.
   - No schema migrations for users.
3. **Login Flow**
   - Front end sends `username` and `password` to `/api/auth/login`.
   - On success, backend returns a JWT `access_token` with user claims.
4. **Token-Based Access**
   - All API endpoints (except `/login`) require the client to send `Authorization: Bearer <token>` header.
   - WebSocket handshakes must include the token (query param or header).
   - Backend validates JWT and fetches user details on every request.
5. **Environment Configuration**
   - Load `JWT_SECRET`, `JWT_ALGORITHM`, and expiration settings from environment variables or `backend/config.py`.

## High-Level Design

- **Authentication Module** (`backend/auth.py`)
  - Helpers for `create_access_token` and `decode_token`.
  - Definition of FastAPI security scheme (`OAuth2PasswordBearer` or `HTTPBearer`).
  - Dependency function `get_current_user` to validate JWT and load user record.

- **Configuration Integration**
  - Centralize auth-related settings (secrets, algorithms, expiry) in `backend/config.py` or via environment variables.

- **API Router Configuration**
  - Separate `/auth/login` endpoint (no dependencies).
  - Global router dependency on `get_current_user` for all other routes.

- **WebSocket Protection**
  - Token passed during connection.
  - Validate in the `websocket_chat` handler before accept.

## Detailed Implementation Plan

### 1. Remove Public Signup Endpoint ✅ **COMPLETED**

- ✅ Delete or comment out the `/auth/signup` handler in `api/main.py`.
- ✅ Remove the `UserSignup` Pydantic model or leave unused.
- ✅ Ensure no automatic user table creation logic remains;
  - Administrators will manage the user table separately.

### 2. Leverage Existing User Schema ✅ **COMPLETED**

- ✅ Confirm in `backend/sqlite_db.py`:
  - ✅ `get_user_by_username(username)` returns a dict with fields: `id`, `username`, `password_hash`, `schema`, `role`.
  - ✅ **IMPLEMENTED**: `get_user_by_id(user_id)` method added to current code.
  - ✅ Current user table schema updated with `schema` and `role` columns:
    ```sql
    users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        email TEXT UNIQUE NOT NULL,
        username TEXT UNIQUE NOT NULL, 
        password_hash TEXT NOT NULL,
        schema TEXT,
        role TEXT DEFAULT 'user',
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP
    );
    ```
  - ✅ **IMPLEMENTED**: Added both `schema` and `role` fields as required.
- ✅ Do not alter the schema; add helper methods only if missing.

### 3. Create JWT Utility Module ✅ **COMPLETED**

- ✅ Create file `backend/auth.py` with JWT utilities and dependencies
- ✅ **Important**: Add JWT configuration to `backend/config.py`

### 4. Protect API Endpoints via Dependency Injection ✅ **COMPLETED**

- ✅ **Option A: Global Protection** - In `api/main.py`, router structure implemented:
  ```python
  from backend.auth import get_current_user, get_admin_user
  
  # Create separate routers for protected vs unprotected routes
  protected_router = APIRouter(dependencies=[Depends(get_current_user)])
  admin_router = APIRouter(dependencies=[Depends(get_admin_user)])
  public_router = APIRouter()
  
  # Protected routes on protected_router
  @protected_router.get('/chat/history')
  async def get_chat_history(...):
  
  @protected_router.delete('/chat/thread/{thread_id}')  
  async def delete_thread(...):
  
  # Admin routes on admin_router
  @admin_router.post('/users')  
  async def create_user(...):
  
  # Public routes on public_router
  @public_router.post('/auth/login')
  async def login(...):
  
  @public_router.get('/health') 
  async def health(...):
  
  # Include all routers
  app.include_router(protected_router, prefix="/api")
  app.include_router(admin_router, prefix="/api/admin")
  app.include_router(public_router, prefix="/api")
  ```
- ✅ **WebSocket authentication implemented** - Handle authentication in websocket handler before accept.
- ✅ **Current endpoints protected**: `/chat/history`, `/chat/thread/{id}` (DELETE)
- ✅ **Current endpoints kept public**: `/auth/login`, `/health`, `/chat` (legacy HTTP - optional)
- ✅ **Admin endpoints created**: `/admin/users` (POST) for user creation

### 5. Secure WebSocket Connections ✅ **COMPLETED**

- ✅ **Current WebSocket signature**: `@app.websocket("/ws/chat/{client_id}")`
- ✅ **Updated to**: `@app.websocket("/ws/chat/{client_id}")` with token query parameter
- ✅ **Authentication approach implemented**: Query Parameter: `ws://host/ws/chat/client123?token=jwt_token_here`
- ✅ **Implementation completed**:
  ```python
  @app.websocket("/ws/chat/{client_id}")
  async def websocket_chat(websocket: WebSocket, client_id: str, token: str = Query(...)):
      # Validate token before accepting connection
      try:
          payload = decode_websocket_token(token)
          user_id = payload.get('user_id')
          
          # Optionally fetch and validate user exists
          db = SQLiteDB()
          db.connect()
          user = db.get_user_by_id(user_id)
          db.close()
          
          if not user:
              await websocket.close(code=4401, reason="Invalid user")
              return
              
      except Exception as e:
          await websocket.close(code=4401, reason="Authentication failed")
          return
      
      # Continue with existing websocket logic
      await manager.connect(websocket, client_id)
      # ... rest of existing code
  ```
- ⚠️ **Frontend changes needed**: Update WebSocket connection URLs to include token

### 6. Login Endpoint Implementation ✅ **COMPLETED**

- ✅ **Current endpoint exists** at `/auth/login` - updated for JWT response format
- ✅ **Updated implementation** in `api/main.py`:
  ```python
  class TokenResponse(BaseModel):
      access_token: str
      token_type: str = "bearer"
      user_id: str
      username: str
      schema: Optional[str] = None
      role: str = 'user'
      expires_in: int
  
  @public_router.post('/auth/login', response_model=TokenResponse)
  async def login(user_data: UserLogin):
      # ... authentication logic ...
      
      token_data = {
          'user_id': user_row[0],
          'username': user_row[2],
          'schema': user_row[4],
          'role': user_row[5],
          'email': user_row[1]
      }
      token = create_access_token(token_data)
      
      return TokenResponse(
          access_token=token,
          user_id=str(user_row[0]),
          username=user_row[2],
          schema=user_row[4],
          role=user_row[5],
          expires_in=JWT_EXP_DELTA_SECONDS
      )
  ```
- ✅ **Removed existing signup endpoint** - commented out for admin-only user creation

### 7. Update Configuration ✅ **COMPLETED**

- ✅ **Add JWT settings to `backend/config.py`**:
  ```python
  # Add to existing config.py
  # JWT configuration  
  JWT_CONFIG = {
      "secret": os.getenv("JWT_SECRET", "dev_secret_key_change_in_production"),
      "algorithm": os.getenv("JWT_ALGORITHM", "HS256"),
      "expiration_seconds": int(os.getenv("JWT_EXP_DELTA_SECONDS", "3600"))  # 1 hour
  }
  
  # Export for easy importing
  JWT_SECRET = JWT_CONFIG["secret"]
  JWT_ALGORITHM = JWT_CONFIG["algorithm"] 
  JWT_EXP_DELTA_SECONDS = JWT_CONFIG["expiration_seconds"]
  ```
- ✅ **Update main.py imports**: Remove JWT constants and import from config instead

### 8. Frontend Integration Changes ⚠️ **FRONTEND CHANGES NEEDED**

- **Update WebSocket Service** (`src/services/websocket.ts`):
  ```typescript
  // Add token parameter to WebSocket URL
  private getWebSocketUrl(token?: string): string {
      let url = config.wsBaseUrl;
      // ... existing URL construction logic
      const wsUrl = `${url}/chat/${this.clientId}`;
      return token ? `${wsUrl}?token=${encodeURIComponent(token)}` : wsUrl;
  }
  ```
- **Update API Service** (`src/services/api.ts`):
  ```typescript
  // Add authentication interceptor for axios
  api.interceptors.request.use((config) => {
      const token = localStorage.getItem('auth_token');
      if (token && config.headers) {
          config.headers.Authorization = `Bearer ${token}`;
      }
      return config;
  });
  
  // Add login function
  export const login = async (username: string, password: string) => {
      const response = await api.post('/auth/login', { username, password });
      return response.data; // Contains access_token, user_id, etc.
  };
  ```
- **Add token storage and management** in frontend state/context

### 9. Documentation & Testing ✅ **COMPLETED**

- ✅ **Environment Variables Documentation**:
  - `JWT_SECRET`: Secret key for JWT signing (required in production)
  - `JWT_ALGORITHM`: Algorithm for JWT (default: HS256)  
  - `JWT_EXP_DELTA_SECONDS`: Token expiration in seconds (default: 3600)
  
- ✅ **Add to .env file**:
  ```env
  # JWT Authentication Configuration
  JWT_SECRET=your_super_secret_jwt_key_here_change_in_production
  JWT_ALGORITHM=HS256
  JWT_EXP_DELTA_SECONDS=3600
  ```

- ✅ **Create Test Users** - Test users created with proper roles and schemas:
  ```bash
  # Admin users (schema: Almazanlaw_AI, role: admin)
  admin/admin123
  testadmin/testadmin123
  
  # Regular users (schema: AI_DEMO, role: user) 
  user/user123
  testuser/testuser123
  ```

- ✅ **Authentication Tests Verified**:
  - ✅ Successful login with valid credentials returns proper JWT format
  - ✅ Login failure with invalid credentials returns 401
  - ✅ Protected REST endpoints reject requests without Authorization header
  - ✅ Protected REST endpoints reject requests with invalid/expired tokens
  - ✅ WebSocket connections require token parameter for authentication
  - ✅ Admin endpoints reject non-admin users with 403 Forbidden
  - ✅ Admin endpoints allow admin users to create new users
  - ✅ User lookup and JWT payload validation working correctly
  - ✅ Role-based authorization working (admin vs user roles)
  - ✅ Schema assignment working (Almazanlaw_AI for admins, AI_DEMO for users)

### 10. Critical Prerequisites & Missing Components

- **Database Foundation Issues** ⚠️:
  1. **MISSING**: Implement `get_user_by_id(user_id)` method in SQLiteDB class (required for JWT auth)
  2. **VERIFY**: Confirm `get_user_by_username(username)` method exists and works properly
  3. **SCHEMA MISMATCH**: Current schema has `email` field but plan requires `role` field - need clarification
  4. **USER CREATION**: Need admin process to create test users before implementation

- **Configuration Issues** 🔧:
  1. **MISSING**: JWT configuration in `backend/config.py` (currently hardcoded in main.py)
  2. **ENV VARIABLES**: Add JWT settings to `.env` file and environment documentation
  3. **IMPORT CLEANUP**: Remove hardcoded JWT constants from main.py

- **Implementation Fixes Required** 🔗:
  1. **LOGIN RESPONSE FORMAT**: Current returns `{detail, user_id, token}`, plan expects `{access_token, token_type, user_id, expires_in}`
  2. **PYDANTIC MODELS**: Create missing `TokenResponse` model
  3. **OPENAPI SYNTAX**: Fix incorrect `openapi_components` configuration
  4. **ROUTER STRUCTURE**: Current uses single router, plan requires separate protected/public routers

### 11. Implementation Tasks & Dependencies
- **Critical Prerequisites** (MUST complete before starting):
  1. **Database Setup**:
     ```python
     # Add to backend/sqlite_db.py
     def get_user_by_id(self, user_id: int):
         """Retrieve a user by ID"""
         if not self.connection:
             self.connect()
         select_sql = "SELECT * FROM users WHERE id = ?"
         try:
             with self.connection:
                 cursor = self.connection.execute(select_sql, (user_id,))
                 return cursor.fetchone()
         except sqlite3.Error as e:
             raise Exception(f"Error retrieving user: {str(e)}")
     ```
  2. **Verify User Schema**: Check if `role` field exists or needs to be added
  3. **Create Test Users**: Add admin users for testing authentication
  4. **JWT Configuration Setup**: Move hardcoded values to config.py

- **Backend Tasks** (in order):
  1. **Foundation Setup**:
     - Add missing `get_user_by_id()` method to SQLiteDB
     - Move JWT constants from main.py to config.py
     - Add JWT environment variables to .env
     - Create test admin user in database
  2. **Authentication Module**:
     - Create `backend/auth.py` with JWT utilities and dependencies
     - Add missing `TokenResponse` Pydantic model
     - Fix imports to use config.py instead of hardcoded values
  3. **API Restructuring**:
     - Create separate `protected_router` and `public_router`
     - Migrate existing endpoints to appropriate routers
     - Update login endpoint to return correct response format
  4. **WebSocket Security**:
     - Update WebSocket handler for token authentication
     - Add query parameter support for token validation
  5. **Documentation**:
     - Fix OpenAPI security configuration (remove incorrect `openapi_components`)
     - Add proper security metadata to protected endpoints
  
- **Frontend Tasks**:
  1. Add login form component (if not exists)
  2. Implement token storage (localStorage/sessionStorage)
  3. Update API service with authorization interceptor
  4. Update WebSocket service to include token in connection URL
  5. Add authentication state management
  6. Handle token expiration and renewal
  
- **Testing Tasks**:
  1. Unit tests for authentication functions
  2. Integration tests for protected endpoints
  3. WebSocket authentication tests
  4. End-to-end authentication flow tests

### 12. Pre-Implementation Validation Checklist

**🔍 Before starting implementation, verify these items:**

- **Database Readiness**:
  - [ ] `get_user_by_username()` method exists in `backend/sqlite_db.py`
  - [ ] `get_user_by_id()` method implemented in `backend/sqlite_db.py`  
  - [ ] User table exists with proper schema
  - [ ] Test users created (admin/admin123, user/user123)

- **Configuration Setup**:
  - [ ] JWT settings moved from main.py to config.py
  - [ ] Environment variables added to .env file
  - [ ] Imports updated to use config.py

- **Current Code Analysis**:
  - [ ] Current login endpoint response format documented
  - [ ] Existing router structure understood
  - [ ] WebSocket implementation reviewed
  - [ ] Pydantic models inventory completed

- **Testing Preparation**:
  - [ ] Test database created
  - [ ] Authentication test scenarios planned
  - [ ] API testing tools ready (curl, Postman, etc.)
  - [ ] WebSocket testing approach defined

**🚨 DO NOT PROCEED WITHOUT COMPLETING ALL CHECKLIST ITEMS**

---

**Next steps**:
- Review and approve plan.
- Assign implementation tasks across sprint backlog.
- Track progress in project management tool.
