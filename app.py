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
    # ONLY use environment variable - NO HARDCODED KEY!
    api_key = os.getenv('DEEPSEEK_API_KEY')
    
    if not api_key:
        raise Exception("DeepSeek API key not found in environment variables")
    
    # Try different possible endpoints - DeepSeek might use different URLs
    possible_endpoints = [
        "https://api.deepseek.com/chat/completions",
        "https://api.deepseek.com/v1/chat/completions"
    ]
    
    headers = {
        'Authorization': f'Bearer {api_key}',
        'Content-Type': 'application/json'
    }
    
    # System prompt that tells the AI exactly what to do
    system_prompt = """You are Structure Flow, an intelligent calendar assistant. 
    Transform the user's unstructured input into a structured calendar schedule. Be mindful of tasks that do or don't fit in the user's presumed work schedule 9-5 work and hour before and after for commute/getting ready, categorize and schedule accordingly.
    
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
        "model": "deepseek-chat",
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_input}
        ],
        "temperature": 0.3,
        "max_tokens": 2000
    }
    
    # Try each possible endpoint
    for api_url in possible_endpoints:
        try:
            print(f"Trying endpoint: {api_url}")
            response = requests.post(api_url, headers=headers, json=payload, timeout=30)
            response.raise_for_status()
            print("✅ API call successful!")
            return response.json()
        except requests.exceptions.RequestException as e:
            print(f"❌ Endpoint {api_url} failed: {e}")
            continue
    
    raise Exception("All API endpoints failed. Please check the DeepSeek API documentation for the correct endpoint.")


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