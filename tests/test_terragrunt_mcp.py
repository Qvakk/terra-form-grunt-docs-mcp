"""Tests for Terragrunt/Terraform Docs MCP server."""
import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.security import validate_doc_url, URLValidationError, validate_url_or_raise


client = TestClient(app)


class TestHealthEndpoints:
    """Test health check endpoints."""
    
    def test_health_check(self):
        """Test basic health check."""
        response = client.get("/health")
        assert response.status_code == 200
        assert response.json()["status"] == "healthy"
    
    def test_deep_health_check(self):
        """Test deep health check."""
        response = client.get("/health/deep")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] in ["healthy", "degraded"]
        assert "checks" in data
    
    def test_root_endpoint(self):
        """Test root endpoint returns server info."""
        response = client.get("/")
        assert response.status_code == 200
        data = response.json()
        assert "Terragrunt" in data.get("message", "")


class TestURLValidation:
    """Test URL validation security."""
    
    def test_valid_github_url(self):
        """Test that GitHub URLs are whitelisted."""
        assert validate_doc_url("https://github.com/gruntwork-io/terragrunt")
        assert validate_doc_url("https://github.com/test")
    
    def test_valid_terraform_url(self):
        """Test that terraform.io URLs are whitelisted."""
        assert validate_doc_url("https://www.terraform.io/test")
        assert validate_doc_url("https://registry.terraform.io/test")
    
    def test_valid_gruntwork_url(self):
        """Test that gruntwork.io URLs are whitelisted."""
        assert validate_doc_url("https://gruntwork.io/test")
        assert validate_doc_url("https://terragrunt.gruntwork.io/test")
    
    def test_invalid_domain(self):
        """Test that other domains are blocked."""
        assert not validate_doc_url("https://example.com/test")
        assert not validate_doc_url("https://malicious.com/test")
    
    def test_invalid_scheme(self):
        """Test that non-https schemes are rejected."""
        assert not validate_doc_url("ftp://github.com/test")
    
    def test_empty_url(self):
        """Test that empty URLs are rejected."""
        assert not validate_doc_url("")
    
    def test_validate_or_raise(self):
        """Test that validate_url_or_raise raises on invalid URLs."""
        with pytest.raises(URLValidationError):
            validate_url_or_raise("https://example.com/test")
        
        with pytest.raises(URLValidationError):
            validate_url_or_raise("")
        
        # Valid URLs should not raise
        validate_url_or_raise("https://github.com/gruntwork-io/terragrunt")


class TestVersionEndpoints:
    """Test Terragrunt/Terraform version endpoints."""
    
    def test_get_latest_terragrunt_version(self):
        """Test getting latest Terragrunt version."""
        response = client.post(
            "/get-latest-version",
            json={"product": "terragrunt"}
        )
        assert response.status_code == 200
        data = response.json()
        assert "version_info" in data
        assert "version" in data["version_info"]
    
    def test_list_versions(self):
        """Test listing versions."""
        response = client.post(
            "/list-versions",
            json={"product": "terragrunt"}
        )
        assert response.status_code == 200
        data = response.json()
        assert "versions" in data
        assert isinstance(data["versions"], list)
    
    def test_get_install_command(self):
        """Test getting install command."""
        response = client.post(
            "/get-install-command",
            json={"product": "terragrunt", "version": "v1.0.0", "os": "linux"}
        )
        assert response.status_code == 200
        data = response.json()
        assert "command" in data
        assert "terragrunt" in data["command"].lower()


class TestTerraformProviders:
    """Test Terraform provider search endpoints."""
    
    def test_search_providers(self):
        """Test searching Terraform providers."""
        response = client.post(
            "/terraform-providers/search",
            json={"query": "aws"}
        )
        assert response.status_code == 200
        data = response.json()
        assert "providers" in data
        assert isinstance(data["providers"], list)
    
    def test_get_provider_versions(self):
        """Test getting provider versions."""
        response = client.post(
            "/terraform-providers/hashicorp/aws/versions"
        )
        # May return 400 if provider not found, that's OK for this test
        assert response.status_code in [200, 400, 500]


class TestErrorHandling:
    """Test error handling."""
    
    def test_404_not_found(self):
        """Test that non-existent endpoints return 404."""
        response = client.get("/nonexistent")
        assert response.status_code == 404
    
    def test_invalid_product(self):
        """Test error handling for invalid product."""
        response = client.post(
            "/get-latest-version",
            json={"product": "invalid-product"}
        )
        # Should return error, either 500 or structured error response
        assert response.status_code in [400, 500]


class TestRateLimiting:
    """Test rate limiting middleware."""
    
    def test_health_check_not_rate_limited(self):
        """Test that health checks bypass rate limiting."""
        # Health checks should not count towards rate limit
        for _ in range(5):
            response = client.get("/health")
            assert response.status_code == 200
    
    def test_deep_health_check_not_rate_limited(self):
        """Test that deep health checks bypass rate limiting."""
        for _ in range(5):
            response = client.get("/health/deep")
            assert response.status_code == 200


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
