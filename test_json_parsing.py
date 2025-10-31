"""Test JSON parsing from various model outputs."""
from core.agent import NexusAgent

test_outputs = [
    # Test 1: JSON inside a fenced code block
    '''```
{"action": "click", "x": 100, "y": 200, "button": "left", "clicks": 1}
```''',

    # Test 2: No code block
    '''Reasoning: I need to click
{"action": "click", "x": 150, "y": 250, "button": "left", "clicks": 1}''',

    # Test 3: Extra text (common model output)
    '''**Reasoning:** The image shows a computer screen with a button. 
I will click at coordinates 300, 400.
{"action": "click", "x": 300, "y": 400, "button": "left", "clicks": 1}''',
]

# Avoid running NexusAgent.__init__ (which requires GUI packages) by creating
# an instance without calling __init__ since _parse_json_from_response does not
# depend on instance state.
agent = NexusAgent.__new__(NexusAgent)

for i, output in enumerate(test_outputs, 1):
    print("\n" + "=" * 50)
    print(f"Test {i}:")
    print(f"Input: {output[:100]}...")
    result = NexusAgent._parse_json_from_response(agent, output)
    print(f"Parsed: {result}")
    print("=" * 50)
