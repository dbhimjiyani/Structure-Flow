from flask import Flask, request, jsonify, render_template
import requests
import os
import json
import logging

# Set up logging
logging.basicConfig(level=logging.DEBUG)

app = Flask(__name__)

@app.route('/')
def home():
    """Serve the main page"""
    return render_template('index.html')

@app.route('/api/schedule', methods=['POST'])
def create_schedule():
    """API endpoint to process user input and return calendar events"""
    try:
        # Get user input from frontend
        user_input = request.json.get('text', '')
        app.logger.info(f"Received user input: {user_input}")
        
        if not user_input:
            return jsonify({'success': False, 'error': 'No text provided'}), 400
        
        # Call DeepSeek AI
        ai_response = call_deepseek_api(user_input)
        app.logger.info(f"DeepSeek API response: {ai_response}")
        
        # Parse the AI response
        events = parse_ai_response(ai_response)
        
        return jsonify({
            'success': True,
            'events': events,
            'message': 'Schedule created successfully!'
        })
        
    except Exception as e:
        app.logger.error(f"Error in create_schedule: {str(e)}")
        return jsonify({
            'success': False,
            'error': f'Something went wrong: {str(e)}'
        }), 500

def call_deepseek_api(user_input):
    """Call DeepSeek API with the user's input"""
    # Your DeepSeek API key - we'll set this as environment variable later
    api_key = os.getenv('DEEPSEEK_API_KEY', 'sk-2df92cfeeb7b41f8878f55adf60dc2dc')
    
    # DeepSeek API endpoint - VERIFY THIS IS CORRECT
    api_url = "https://api.deepseek.com/chat/completions"  # This might need adjustment
    
    headers = {
        'Authorization': f'Bearer {api_key}',
        'Content-Type': 'application/json'
    }
    
    # System prompt that tells the AI exactly what to do
    system_prompt = """You are Structure Flow, an intelligent calendar assistant. 
    Transform the user's unstructured input into a structured calendar schedule.
    
    Return ONLY valid JSON with this exact structure:
    {
        "events": [
            {
                "title": "Descriptive event title",
                "duration_minutes": 60,
                "suggested_time": "tomorrow 10:00",  # or specific time if mentioned
                "category": "work|health|personal|learning"
            }
        ]
    }
    
    Example user input: "I need to write a blog post and go to the gym 3 times this week"
    Example response: 
    {
        "events": [
            {"title": "Write blog post outline", "duration_minutes": 60, "suggested_time": "tomorrow 10:00", "category": "work"},
            {"title": "Gym session", "duration_minutes": 90, "suggested_time": "tomorrow 18:00", "category": "health"},
            {"title": "Gym session", "duration_minutes": 90, "suggested_time": "Wednesday 18:00", "category": "health"},
            {"title": "Gym session", "duration_minutes": 90, "suggested_time": "Friday 18:00", "category": "health"}
        ]
    }"""
    
    payload = {
        "model": "deepseek-chat",  # Verify this model name
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_input}
        ],
        "temperature": 0.3
    }
    
    try:
        response = requests.post(api_url, headers=headers, json=payload, timeout=30)
        response.raise_for_status()  # Raises exception for bad status codes
        return response.json()
    except requests.exceptions.RequestException as e:
        raise Exception(f"API call failed: {str(e)}")

def parse_ai_response(ai_response):
    """Extract events from AI response"""
    try:
        # The AI response structure might vary - let's handle different cases
        if 'choices' in ai_response:
            content = ai_response['choices'][0]['message']['content']
        else:
            content = ai_response.get('content', str(ai_response))
        
        # Parse the JSON from the AI's response
        parsed_data = json.loads(content)
        return parsed_data.get('events', [])
        
    except (KeyError, json.JSONDecodeError) as e:
        # If parsing fails, return some dummy data for testing
        app.logger.warning(f"Failed to parse AI response, using fallback: {e}")
        return [
            {
                "title": "Sample Task - Check API Connection",
                "duration_minutes": 60,
                "suggested_time": "tomorrow 14:00",
                "category": "work"
            }
        ]

if __name__ == '__main__':
    # Run the Flask app
    app.run(debug=True, host='0.0.0.0', port=5000)