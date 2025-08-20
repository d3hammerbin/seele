import pytest
import pytest_asyncio
import asyncio
from typing import AsyncGenerator, Generator
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.main import app
from app.database.session import get_db
from app.models.base import Base
from app.core.config import settings
from app.models.user import User
from app.models.server import Server, ServerType, ServerStatus, OperatingSystem
from app.models.resource import Resource
from app.models.audit_log import AuditLog
# Password function removed - handled by LDAP

# Test database URL
TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"

# Create test engine
test_engine = create_async_engine(
    TEST_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
    echo=False
)

# Create test session factory
TestSessionLocal = sessionmaker(
    test_engine,
    class_=AsyncSession,
    expire_on_commit=False
)


@pytest.fixture(scope="session")
def event_loop() -> Generator:
    """Create an instance of the default event loop for the test session."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest_asyncio.fixture(scope="session")
async def test_db() -> AsyncGenerator[AsyncSession, None]:
    """Create test database and tables."""
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    
    async with TestSessionLocal() as session:
        yield session
    
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


@pytest_asyncio.fixture
async def db_session(test_db: AsyncSession) -> AsyncGenerator[AsyncSession, None]:
    """Create a fresh database session for each test."""
    async with TestSessionLocal() as session:
        yield session
        # Remove rollback to avoid interfering with test data


@pytest_asyncio.fixture
async def client(db_session: AsyncSession) -> AsyncGenerator[AsyncClient, None]:
    """Create test client with database session override."""
    from fastapi import FastAPI
    from app.routes import api_router
    from app.routes.monitoring import router as monitoring_router
    from app.database.session import get_db
    
    # Create a test app without problematic middlewares
    test_app = FastAPI(
        title="Seele Test App",
        description="Test version without middlewares",
        version="1.0.0"
    )
    
    # Include only the necessary routes
    test_app.include_router(api_router, prefix="/api/v1")
    test_app.include_router(monitoring_router, prefix="/api/v1", tags=["Monitoring"])
    
    async def override_get_db():
        return db_session
    
    test_app.dependency_overrides[get_db] = override_get_db
    
    async with AsyncClient(app=test_app, base_url="http://test") as ac:
        yield ac
    
    test_app.dependency_overrides.clear()


@pytest_asyncio.fixture
async def test_user(db_session: AsyncSession) -> User:
    """Create a test user."""
    import uuid
    unique_id = str(uuid.uuid4())[:8]
    user = User(
        username=f"testuser_{unique_id}",
        email=f"test_{unique_id}@example.com",
        full_name="Test User",
        # hashed_password removed - handled by LDAP
        is_active=True
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)
    return user


@pytest_asyncio.fixture
async def test_admin_user(db_session: AsyncSession) -> User:
    """Create a test admin user."""
    from app.models.user import UserRole
    import uuid
    unique_id = str(uuid.uuid4())[:8]
    admin_user = User(
        username=f"admin_{unique_id}",
        email=f"admin_{unique_id}@example.com",
        full_name="Admin User",
        role=UserRole.ADMIN,
        is_active=True
    )
    db_session.add(admin_user)
    await db_session.commit()
    await db_session.refresh(admin_user)
    return admin_user


@pytest_asyncio.fixture
async def test_server(db_session: AsyncSession) -> Server:
    """Create a test server."""
    import uuid
    unique_id = str(uuid.uuid4())[:8]
    server = Server(
        name=f"test_server_{unique_id}",
        hostname=f"testhost_{unique_id}.local",
        ip_address="192.168.1.100",
        server_type=ServerType.VIRTUAL,
        status=ServerStatus.ONLINE,
        operating_system=OperatingSystem.LINUX,
        notes="Test server for unit tests"
    )
    db_session.add(server)
    await db_session.commit()
    await db_session.refresh(server)
    return server


# Note: Role model has been replaced with UserRole enum in User model
# Role-based functionality is now handled through User.role field


@pytest_asyncio.fixture
async def auth_headers(test_user: User) -> dict:
    """Create authentication headers for test user."""
    from app.core.security import create_access_token
    
    access_token = create_access_token(
        subject=str(test_user.id)
    )
    return {"Authorization": f"Bearer {access_token}"}


@pytest_asyncio.fixture
async def admin_auth_headers(test_admin_user: User) -> dict:
    """Create authentication headers for admin user."""
    from app.core.security import create_access_token
    
    access_token = create_access_token(
        subject=str(test_admin_user.id)
    )
    return {"Authorization": f"Bearer {access_token}"}


@pytest.fixture
def mock_ldap_connection():
    """Mock LDAP connection for testing."""
    from unittest.mock import Mock, patch
    
    with patch('app.auth.ldap.LDAPConnection') as mock_ldap:
        mock_instance = Mock()
        mock_ldap.return_value = mock_instance
        
        # Configure mock responses
        mock_instance.authenticate.return_value = True
        mock_instance.get_user_info.return_value = {
            'username': 'testuser',
            'email': 'test@example.com',
            'full_name': 'Test User',
            'groups': ['users']
        }
        
        yield mock_instance


@pytest.fixture
def mock_redis():
    """Mock Redis connection for testing."""
    from unittest.mock import Mock, patch
    
    with patch('app.core.cache.redis_client') as mock_redis:
        mock_instance = Mock()
        mock_redis.return_value = mock_instance
        
        # Configure mock responses
        mock_instance.get.return_value = None
        mock_instance.set.return_value = True
        mock_instance.delete.return_value = True
        mock_instance.exists.return_value = False
        
        yield mock_instance


@pytest.fixture
def sample_file():
    """Create a sample file for upload testing."""
    import tempfile
    import os
    
    with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as f:
        f.write("This is a test file content.")
        temp_file_path = f.name
    
    yield temp_file_path
    
    # Cleanup
    if os.path.exists(temp_file_path):
        os.unlink(temp_file_path)


# Test configuration overrides
@pytest.fixture(autouse=True)
def override_settings():
    """Override settings for testing."""
    original_values = {}
    
    # Override specific settings for testing
    test_overrides = {
        'ENVIRONMENT': 'testing',
        'DATABASE_URL': TEST_DATABASE_URL,
        'SECRET_KEY': 'test-secret-key',
        'ACCESS_TOKEN_EXPIRE_MINUTES': 30,
        'ENABLE_METRICS': False,  # Disable metrics during testing
        'LOG_LEVEL': 'ERROR'  # Reduce log noise during testing
    }
    
    # Store original values and apply overrides
    for key, value in test_overrides.items():
        if hasattr(settings, key):
            original_values[key] = getattr(settings, key)
            setattr(settings, key, value)
    
    yield
    
    # Restore original values
    for key, value in original_values.items():
        setattr(settings, key, value)


# Utility functions for tests
class TestUtils:
    """Utility functions for testing."""
    
    @staticmethod
    async def create_test_data(db_session: AsyncSession, model_class, **kwargs):
        """Create test data for any model."""
        instance = model_class(**kwargs)
        db_session.add(instance)
        await db_session.commit()
        await db_session.refresh(instance)
        return instance
    
    @staticmethod
    def assert_response_structure(response_data: dict, expected_keys: list):
        """Assert that response has expected structure."""
        for key in expected_keys:
            assert key in response_data, f"Missing key: {key}"
    
    @staticmethod
    def assert_error_response(response_data: dict, expected_status: int = None):
        """Assert that response is an error response."""
        assert "detail" in response_data or "error" in response_data
        if expected_status:
            assert response_data.get("status_code") == expected_status


@pytest.fixture
def test_utils():
    """Provide test utilities."""
    return TestUtils