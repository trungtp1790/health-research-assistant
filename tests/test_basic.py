"""
Basic tests for Health Research Assistant.
"""
import pytest
import os
import tempfile
from unittest.mock import patch, MagicMock
from assistant.tools.ltm_sqlite import (
    ns_path, upsert_profile, read_profile, 
    add_collection_note, fetch_collection, delete_collection
)
from assistant.tools.web import _is_medical_result
from assistant.graph.nodes import _detect_language, _extract_user_name


class TestLTM:
    """Test Long-Term Memory functionality."""
    
    def test_ns_path(self):
        """Test namespace path creation."""
        assert ns_path(["health", "user123", "facts"]) == "health/user123/facts"
        assert ns_path(["health", None, "facts"]) == "health/facts"
        assert ns_path([]) == ""
    
    def test_profile_operations(self):
        """Test profile creation and retrieval."""
        with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as tmp:
            db_path = tmp.name
        
        try:
            # Mock the database path
            with patch.dict(os.environ, {"MEMORY_DB": db_path}):
                # Test upsert and read
                test_data = {"name": "Test User", "preferences": {"theme": "dark"}}
                upsert_profile("test_user", test_data)
                
                retrieved = read_profile("test_user")
                assert retrieved == test_data
                
                # Test non-existent user
                assert read_profile("nonexistent") is None
        finally:
            os.unlink(db_path)
    
    def test_collection_operations(self):
        """Test collection operations."""
        with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as tmp:
            db_path = tmp.name
        
        try:
            with patch.dict(os.environ, {"MEMORY_DB": db_path}):
                # Add items to collection
                add_collection_note(("health", "test", "facts"), {"fact": "test fact"})
                add_collection_note(("health", "test", "facts"), {"fact": "another fact"})
                
                # Fetch collection
                items = fetch_collection(("health", "test", "facts"))
                assert len(items) == 2
                assert "fact" in items[0]
                
                # Delete collection
                deleted = delete_collection(("health", "test", "facts"))
                assert deleted == 2
                
                # Verify deletion
                items = fetch_collection(("health", "test", "facts"))
                assert len(items) == 0
        finally:
            os.unlink(db_path)


class TestWebTools:
    """Test web search utilities."""
    
    def test_medical_result_filter(self):
        """Test medical relevance filtering."""
        # Medical content should pass
        assert _is_medical_result(
            "Diabetes Treatment Guidelines",
            "Clinical trial shows improved outcomes",
            "https://nejm.org/article"
        )
        
        # Non-medical content should fail
        assert not _is_medical_result(
            "Best Pizza Recipes",
            "Delicious homemade pizza",
            "https://food.com/recipe"
        )
        
        # Trusted medical domains should pass
        assert _is_medical_result(
            "Random Title",
            "Some content",
            "https://pubmed.ncbi.nlm.nih.gov/12345"
        )


class TestLanguageDetection:
    """Test language detection functionality."""
    
    def test_english_detection(self):
        """Test English language detection."""
        assert _detect_language("What are the symptoms of diabetes?") == "en"
        assert _detect_language("Clinical trial results show") == "en"
        assert _detect_language("") == "en"
    
    def test_vietnamese_detection(self):
        """Test Vietnamese language detection."""
        assert _detect_language("Triệu chứng của bệnh tiểu đường là gì?") == "vi"
        assert _detect_language("Tên tôi là Nguyễn Văn A") == "vi"
        assert _detect_language("Điều trị y khoa") == "vi"


class TestNameExtraction:
    """Test user name extraction."""
    
    def test_english_name_extraction(self):
        """Test English name extraction."""
        assert _extract_user_name("My name is John Smith") == "John Smith"
        assert _extract_user_name("Hello, my name is Alice Johnson") == "Alice Johnson"
        assert _extract_user_name("I am Bob") == None
    
    def test_vietnamese_name_extraction(self):
        """Test Vietnamese name extraction."""
        assert _extract_user_name("Tên tôi là Nguyễn Văn A") == "Nguyễn Văn A"
        assert _extract_user_name("Xin chào, tên tôi là Trần Thị B") == "Trần Thị B"
        assert _extract_user_name("Tôi là C") == None
    
    def test_no_name_extraction(self):
        """Test cases where no name should be extracted."""
        assert _extract_user_name("What are the symptoms?") == None
        assert _extract_user_name("") == None
        assert _extract_user_name("My favorite color is blue") == None


if __name__ == "__main__":
    pytest.main([__file__])
