import pytest
from app.parser import parse_brief

# We will need to mock the Claude API to test this deterministically or just patch the anthropic client.
# The prompt says "Also write test_parser.py with these 3 test cases...", which probably implies we should mock Anthropics response or actually call it.
# To ensure tests pass offline or without API key, we should mock the Anthropic client.
from unittest.mock import patch

@patch('app.parser.Anthropic')
def test_parse_brief_3bhk(mock_anthropic):
    mock_instance = mock_anthropic.return_value
    mock_response = mock_instance.messages.create.return_value
    mock_response.content = [
        type('Content', (), {'text': '''
        [
            {"type": "bedroom", "count": 3, "min_area_sqft": 150, "max_area_sqft": 200, "adjacency_preferences": ["bathroom"]},
            {"type": "living_room", "count": 1, "min_area_sqft": 200, "max_area_sqft": 300, "adjacency_preferences": []},
            {"type": "kitchen", "count": 1, "min_area_sqft": 100, "max_area_sqft": 150, "adjacency_preferences": ["living_room", "dining"]},
            {"type": "bathroom", "count": 2, "min_area_sqft": 40, "max_area_sqft": 60, "adjacency_preferences": ["bedroom"]},
            {"type": "study", "count": 1, "min_area_sqft": 80, "max_area_sqft": 100, "adjacency_preferences": []}
        ]
        '''})
    ]
    
    specs = parse_brief("3BHK, 1500 sq ft, open kitchen, 1 study, maximize natural light", 1500.0)
    
    # Assert correct room count
    types_counts = {s.type: s.count for s in specs}
    assert types_counts.get("bedroom") == 3
    assert types_counts.get("bathroom") >= 2
    assert types_counts.get("kitchen") == 1
    assert types_counts.get("living_room") == 1
    assert types_counts.get("study") == 1
    
    # Check open kitchen adjacency
    kitchen_spec = next(s for s in specs if s.type == "kitchen")
    assert "living_room" in kitchen_spec.adjacency_preferences
    assert "dining" in kitchen_spec.adjacency_preferences
    
    # Check total area
    total_area = sum(s.min_area_sqft * s.count for s in specs)
    assert total_area <= 1500 * 0.85

@patch('app.parser.Anthropic')
def test_parse_brief_2bhk(mock_anthropic):
    mock_instance = mock_anthropic.return_value
    mock_response = mock_instance.messages.create.return_value
    mock_response.content = [
        type('Content', (), {'text': '''
        [
            {"type": "bedroom", "count": 2, "min_area_sqft": 120, "max_area_sqft": 150, "adjacency_preferences": ["bathroom"]},
            {"type": "living_room", "count": 1, "min_area_sqft": 150, "max_area_sqft": 200, "adjacency_preferences": []},
            {"type": "kitchen", "count": 1, "min_area_sqft": 80, "max_area_sqft": 100, "adjacency_preferences": []},
            {"type": "bathroom", "count": 1, "min_area_sqft": 40, "max_area_sqft": 50, "adjacency_preferences": []}
        ]
        '''})
    ]
    
    specs = parse_brief("2BHK, 900 sqft, compact, north-facing", 900.0)
    types_counts = {s.type: s.count for s in specs}
    assert types_counts.get("bedroom") == 2
    
    total_area = sum(s.min_area_sqft * s.count for s in specs)
    assert total_area <= 900 * 0.85

@patch('app.parser.Anthropic')
def test_parse_brief_4bhk(mock_anthropic):
    mock_instance = mock_anthropic.return_value
    mock_response = mock_instance.messages.create.return_value
    mock_response.content = [
        type('Content', (), {'text': '''
        [
            {"type": "bedroom", "count": 4, "min_area_sqft": 200, "max_area_sqft": 300, "adjacency_preferences": ["bathroom"]},
            {"type": "living_room", "count": 1, "min_area_sqft": 300, "max_area_sqft": 400, "adjacency_preferences": []},
            {"type": "kitchen", "count": 1, "min_area_sqft": 150, "max_area_sqft": 200, "adjacency_preferences": []},
            {"type": "bathroom", "count": 3, "min_area_sqft": 50, "max_area_sqft": 70, "adjacency_preferences": []},
            {"type": "study", "count": 1, "min_area_sqft": 120, "max_area_sqft": 150, "adjacency_preferences": []},
            {"type": "balcony", "count": 2, "min_area_sqft": 50, "max_area_sqft": 80, "adjacency_preferences": ["bedroom", "living_room"]},
            {"type": "utility", "count": 1, "min_area_sqft": 80, "max_area_sqft": 100, "adjacency_preferences": []}
        ]
        '''})
    ]
    
    specs = parse_brief("4BHK duplex, 2800 sqft, home office, 2 balconies, servants quarters", 2800.0)
    types_counts = {s.type: s.count for s in specs}
    assert types_counts.get("bedroom") == 4
    assert types_counts.get("balcony") == 2
    assert types_counts.get("study") == 1
    
    total_area = sum(s.min_area_sqft * s.count for s in specs)
    assert total_area <= 2800 * 0.85
