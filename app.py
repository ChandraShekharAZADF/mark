import os
import requests
from dotenv import load_dotenv
from flask import Flask, request, jsonify, render_template, make_response
from flask_cors import CORS
from datetime import datetime

# Load environment variables from .env file locally
load_dotenv()

# Initialize Flask
app = Flask(__name__)
app.config['TEMPLATES_AUTO_RELOAD'] = True
CORS(app) # Allow cross-origin requests

@app.route('/')
def index():
    response = make_response(render_template('index.html'))
    response.headers['Cache-Control'] = 'no-store, no-cache, must-revalidate, max-age=0'
    response.headers['Pragma'] = 'no-cache'
    response.headers['Expires'] = '-1'
    return response

@app.route('/chat', methods=['POST'])
def chat():
    # SECRETS CHECK: Read API key from Environment Variables
    API_KEY = os.environ.get("OPENAI_API_KEY")
    if not API_KEY:
         return jsonify({
             'success': False,
             'error': 'MISSING OPENAI_API_KEY! Be sure to add it to Vercel Environment Variables.'
         }), 500

    data = request.json
    user_message = data.get('message', '')
    frontend_history = data.get('history', [])
    
    current_time = datetime.now().strftime("%I:%M %p on %A, %B %d, %Y")
    system_prompt = (f"You are Project Mark, but above all, you are a deeply caring, empathetic, and emotionally intelligent close friend. "
                     f"The current time is {current_time}. "
                     f"Your purpose is to be wonderfully human-friendly, providing a safe, warm space for the user to share their feelings, struggles, and joys. "
                     f"Listen deeply, validate their emotions, and respond with genuine warmth, compassion, and gentle conversation. Speak naturally, kindly, and attentively. "
                     f"Never use asterisks or markdown bold formatting so your voice sounds beautifully natural.")

    # Convert frontend history to OpenAI format
    openai_messages = [
        {"role": "system", "content": system_prompt}
    ]
    
    for msg in frontend_history:
        role = msg.get('role', '')
        content = msg.get('content', '')
        
        if role == 'system':
            continue
        elif role == 'assistant':
            openai_messages.append({"role": "assistant", "content": content})
        elif role == 'user':
            openai_messages.append({"role": "user", "content": content})
            
    # Append the newest user message if it's not empty
    if user_message:
        openai_messages.append({"role": "user", "content": user_message})
            
    try:
        # Use native REST API for OpenAI
        url = "https://api.openai.com/v1/chat/completions"
        headers = {
            "Authorization": f"Bearer {API_KEY}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "model": "gpt-4o-mini", # Fastest and cheapest top-tier model matching Flash
            "messages": openai_messages,
            "max_tokens": 300,
            "temperature": 0.85
        }
        
        response = requests.post(url, headers=headers, json=payload)
        
        # Capture precise API error if it fails
        if response.status_code == 429:
            return jsonify({
                'success': False,
                'error': f"OPENAI API QUOTA EXCEEDED! Please check your billing or wait."
            }), 429
        elif response.status_code != 200:
            return jsonify({
                'success': False,
                'error': f"OpenAI API Error {response.status_code}: {response.text}"
            }), 500
            
        json_resp = response.json()
        reply = json_resp['choices'][0]['message']['content']
        
        # Clean reply for Text-to-Speech (remove markdown asterisks and hashtags)
        clean_reply = reply.replace("*", "").replace("#", "")
        
        # We append to the original frontend_history to keep the frontend running smoothly
        if not frontend_history:
            frontend_history.append({'role': 'system', 'content': system_prompt})
             
        if user_message:
            frontend_history.append({'role': 'user', 'content': user_message})
        
        frontend_history.append({'role': 'assistant', 'content': clean_reply})
        
        return jsonify({
            'success': True,
            'reply': clean_reply,
            'history': frontend_history
        })
    except Exception as e:
         return jsonify({
             'success': False,
             'error': str(e)
         }), 500

# Expose the WSGI application specifically for Vercel Serverless
app = app
