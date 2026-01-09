"""
Enhanced Voice Agent with Advanced Features - COMPLETE VERSION WITH INLINE COMMENTS
Requirements: pip install langchain langchain-openai langchain-community openai speechrecognition pyttsx3 pyaudio python-dotenv colorama
"""
import speech_recognition as sr  # For converting speech to text
import pyttsx3  # For converting text to speech
from langchain_openai import ChatOpenAI  # OpenAI's chat model
from langchain_community.chat_message_histories import ChatMessageHistory  # Store conversation history
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder  # Create AI prompts
from langchain_core.runnables.history import RunnableWithMessageHistory  # Maintain conversation context
import os  # File handling and environment variables
import sys  # System-specific parameters
import time  # Time-related operations
import json  # JSON file operations
from datetime import datetime  # Get current date and time
from dotenv import load_dotenv  # Load .env file
from colorama import init, Fore, Back, Style  # Colored terminal output

init(autoreset=True)  # Initialize colorama with auto-reset
load_dotenv()  # Load environment variables from .env file

class EnhancedVoiceAgent:
    def __init__(self):  # Initialize the voice agent
        self.recognizer = sr.Recognizer()  # Create speech recognizer
        self.microphone = sr.Microphone()  # Create microphone object
        self.tts_engine = pyttsx3.init()  # Initialize text-to-speech engine
        self.setup_voice()  # Configure voice properties
        self.user_name = None  # Store user's name (NOT persisted - only for current session)
        self.personality_mode = "friendly"  # Current personality (friendly/professional/funny/poetic)
        self.conversation_count = 0  # Track number of conversations
        self.load_user_profile()  # Load saved user data (personality and count only, NOT name)
        self.setup_langchain()  # Initialize AI components
        self.show_welcome_screen()  # Display welcome message
    
    def show_welcome_screen(self):  # Display attractive welcome screen
        print(Fore.CYAN + Style.BRIGHT + """
        ╔═══════════════════════════════════════════════════════════╗
        ║                                                           ║
        ║           🤖 ENHANCED VOICE ASSISTANT 2.0 🎤             ║
        ║                                                           ║
        ║              Powered by AI & Natural Language             ║
        ║                                                           ║
        ╚═══════════════════════════════════════════════════════════╝
        """)
        print(Fore.YELLOW + Style.BRIGHT + "\n        ✨ Available Commands ✨\n")
        print(Fore.GREEN + "        🎭 'change personality' - Switch personality mode")
        print(Fore.GREEN + "        😂 'tell me a joke' - Hear a funny joke")
        print(Fore.GREEN + "        🔊 'change voice' - Modify voice settings")
        print(Fore.GREEN + "        📊 'my stats' - View conversation statistics")
        print(Fore.GREEN + "        👋 'exit/quit/goodbye' - Close assistant\n")
        print(Fore.MAGENTA + "        💡 Tip: Speak clearly and pause for 1 second after!\n")
        print("        " + "═" * 55 + "\n")
    
    def load_user_profile(self):  # Load user profile from JSON file (personality and stats only, NOT name)
        try:
            if os.path.exists('user_profile.json'):  # Check if profile file exists
                with open('user_profile.json', 'r') as f:  # Open file in read mode
                    profile = json.load(f)  # Parse JSON into dictionary
                    # NOTE: We do NOT load the name anymore - user must introduce themselves each session
                    self.personality_mode = profile.get('personality', 'friendly')  # Get personality mode
                    self.conversation_count = profile.get('conversation_count', 0)  # Get conversation count
        except:  # Ignore errors and use defaults
            pass
    
    def save_user_profile(self):  # Save user profile to JSON file (personality and stats only, NOT name)
        profile = {  # Create profile dictionary
            # NOTE: We do NOT save the name - it's only stored in memory for current session
            'personality': self.personality_mode,  # Current personality
            'conversation_count': self.conversation_count,  # Total conversations
            'last_used': datetime.now().strftime("%Y-%m-%d %H:%M:%S")  # Last used timestamp
        }
        with open('user_profile.json', 'w') as f:  # Open file in write mode
            json.dump(profile, f, indent=4)  # Write dictionary as formatted JSON
    
    def setup_voice(self):  # Configure text-to-speech voice
        voices = self.tts_engine.getProperty('voices')  # Get all available voices
        female_voice = None  # Variable for female voice ID
        for voice in voices:  # Loop through all voices
            if 'female' in voice.name.lower() or 'zira' in voice.name.lower():  # Check for female voice
                female_voice = voice.id  # Save female voice ID
                break  # Stop searching
            elif len(voices) > 1 and voices.index(voice) == 1:  # Use second voice as fallback
                female_voice = voice.id  # Save voice ID
        if female_voice:  # If female voice found
            self.tts_engine.setProperty('voice', female_voice)  # Set female voice
            print(f"{Fore.GREEN}✓ Using voice: Female")  # Confirm selection
        else:  # No female voice found
            self.tts_engine.setProperty('voice', voices[0].id)  # Use first available voice
            print(f"{Fore.GREEN}✓ Using default voice")  # Confirm selection
        self.tts_engine.setProperty('rate', 145)  # Set speaking rate (slower = 145 WPM)
        self.tts_engine.setProperty('volume', 0.9)  # Set volume (0.0 to 1.0)
    
    def get_personality_prompt(self):  # Get AI personality description
        personalities = {  # Dictionary of personality prompts
            'friendly': "You are a warm, kind, and friendly voice assistant. You're supportive, caring, and always eager to help with a gentle tone.",
            'professional': "You are a professional and efficient voice assistant. You provide clear, concise, and accurate information in a business-like manner.",
            'funny': "You are a witty and humorous voice assistant. You love making people laugh with clever jokes and playful responses while still being helpful.",
            'poetic': "You are a poetic and artistic voice assistant. You speak in beautiful, flowing language and often use metaphors and elegant expressions."
        }
        return personalities.get(self.personality_mode, personalities['friendly'])  # Return personality prompt
    
    def setup_langchain(self):  # Setup LangChain and OpenAI connection
        api_key = os.getenv("OPENAI_API_KEY")  # Get API key from environment
        if not api_key:  # Check if API key exists
            raise ValueError("OPENAI_API_KEY not found in .env file.")  # Raise error if missing
        self.llm = ChatOpenAI(  # Create OpenAI chat model
            model="gpt-3.5-turbo",  # Use GPT-3.5-turbo
            temperature=0.7,  # Creativity level (0=focused, 1=creative)
            api_key=api_key  # API key
        )
        self.message_history = ChatMessageHistory()  # Initialize conversation memory
        current_date = datetime.now().strftime("%B %d, %Y")  # Get formatted date
        current_time = datetime.now().strftime("%I:%M %p")  # Get formatted time
        personality_prompt = self.get_personality_prompt()  # Get personality description
        user_context = f"The user's name is {self.user_name}." if self.user_name else "You don't know the user's name yet."  # User context
        prompt = ChatPromptTemplate.from_messages([  # Create prompt template
            ("system", f"{personality_prompt} Keep responses concise and conversational. Today's date is {current_date} and the current time is {current_time}. {user_context}"),  # System message
            MessagesPlaceholder(variable_name="history"),  # Conversation history placeholder
            ("human", "{input}")  # User input placeholder
        ])
        chain = prompt | self.llm  # Combine prompt and AI model
        self.conversation = RunnableWithMessageHistory(  # Create conversation chain with history
            chain,  # The prompt + AI chain
            lambda session_id: self.message_history,  # Get message history
            input_messages_key="input",  # Key for user input
            history_messages_key="history"  # Key for history
        )
    
    def listen(self):  # Listen to user's voice and convert to text
        print(f"\n{Fore.CYAN}🎤 Listening... (Speak now and pause when done)")  # Show listening message
        with self.microphone as source:  # Open microphone
            self.recognizer.adjust_for_ambient_noise(source, duration=1)  # Calibrate for background noise
            self.recognizer.pause_threshold = 1.2  # Seconds of silence before stopping (1.2s)
            self.recognizer.energy_threshold = 4000  # Minimum audio energy for speech
            self.recognizer.dynamic_energy_threshold = True  # Auto-adjust to environment
            try:
                audio = self.recognizer.listen(source, timeout=10, phrase_time_limit=15)  # Capture audio (10s timeout, 15s max speech)
                print(f"{Fore.YELLOW}🔄 Processing your speech...")  # Show processing message
                text = self.recognizer.recognize_google(audio, language='en-IN')  # Convert speech to text (Indian English)
                print(f"{Fore.BLUE}✓ You said: {text}")  # Display recognized text
                return text  # Return the text
            except sr.WaitTimeoutError:  # No speech detected
                print(f"{Fore.RED}⏱️ No speech detected - please try again")  # Show timeout message
                return None  # Return None
            except sr.UnknownValueError:  # Speech not understood
                print(f"{Fore.RED}❌ Could not understand - please speak clearly")  # Show error message
                return None  # Return None
            except sr.RequestError as e:  # API error
                print(f"{Fore.RED}❌ Speech recognition error: {e}")  # Show error message
                return None  # Return None
    
    def speak(self, text):  # Convert text to speech and speak it
        print(f"{Fore.MAGENTA}🤖 Assistant: {Style.BRIGHT}{text}")  # Display assistant's response
        self.tts_engine.say(text)  # Queue text for speech
        self.tts_engine.runAndWait()  # Wait for speech to complete
    
    def handle_special_commands(self, user_input):  # Process special voice commands
        lower_input = user_input.lower()  # Convert to lowercase
        if 'change personality' in lower_input or 'switch personality' in lower_input:  # Check for personality change
            return self.change_personality()  # Execute personality change
        if 'my stats' in lower_input or 'statistics' in lower_input:  # Check for stats request
            return self.show_statistics()  # Show statistics
        if 'change voice' in lower_input:  # Check for voice change request
            return self.change_voice_settings()  # Show voice settings
        if not self.user_name and ('my name is' in lower_input or 'i am' in lower_input):  # Check for name introduction
            words = user_input.split()  # Split input into words
            if 'is' in words:  # Check if 'is' exists
                idx = words.index('is')  # Find position of 'is'
                if idx + 1 < len(words):  # Check if name exists after 'is'
                    self.user_name = words[idx + 1].strip('.,!?')  # Extract and clean name
                    self.save_user_profile()  # Save profile (without name - only stats)
                    self.setup_langchain()  # Reinitialize AI to update context with name
                    return f"Nice to meet you, {self.user_name}! I'll remember that for this session."  # Return greeting
        return None  # No special command matched
    
    def change_personality(self):  # Change AI personality mode
        personalities = ['friendly', 'professional', 'funny', 'poetic']  # List of personalities
        current_idx = personalities.index(self.personality_mode)  # Get current index
        next_idx = (current_idx + 1) % len(personalities)  # Calculate next index (wraps around)
        self.personality_mode = personalities[next_idx]  # Update personality
        self.setup_langchain()  # Reinitialize AI with new personality
        self.save_user_profile()  # Save updated profile
        responses = {  # Response messages
            'friendly': "I'm switching to friendly mode! I'll be warm and supportive.",
            'professional': "Switching to professional mode. I'll be efficient and business-like.",
            'funny': "Switching to funny mode! Get ready for some laughs!",
            'poetic': "Switching to poetic mode. I shall speak with artistic elegance."
        }
        return responses[self.personality_mode]  # Return confirmation message
    
    def show_statistics(self):  # Display user statistics
        stats = f"""
        {Fore.CYAN}📊 Your Statistics:
        {Fore.GREEN}• Total Conversations: {self.conversation_count}
        {Fore.GREEN}• Current Personality: {self.personality_mode.title()}
        {Fore.GREEN}• Current Session Name: {self.user_name if self.user_name else 'Not set yet'}
        """
        print(stats)  # Print statistics to terminal
        return f"You've had {self.conversation_count} conversations with me! Your current personality mode is {self.personality_mode}."  # Return spoken response
    
    def change_voice_settings(self):  # Display available voices
        voices = self.tts_engine.getProperty('voices')  # Get all voices
        print(f"\n{Fore.CYAN}Available voices on your system:")  # Print header
        for i, voice in enumerate(voices):  # Loop through voices
            print(f"{Fore.GREEN}{i}: {voice.name}")  # Print voice name
        return "You can see the available voices above. To change, you can modify the code or I can adjust my speaking rate!"  # Return message
    
    def process_input(self, user_input):  # Process user input through AI
        try:
            special_response = self.handle_special_commands(user_input)  # Check for special commands
            if special_response:  # If special command found
                return special_response  # Return special command response
            response = self.conversation.invoke(  # Send to AI
                {"input": user_input},  # User's input
                config={"configurable": {"session_id": "voice_session"}}  # Session config
            )
            self.conversation_count += 1  # Increment conversation counter
            self.save_user_profile()  # Save updated count
            return response.content  # Return AI response
        except Exception as e:  # Handle errors
            return f"Sorry, I encountered an error: {str(e)}"  # Return error message
    
    def run(self):  # Main conversation loop
        greeting = "Hello! I'm your enhanced voice assistant. What's your name?"  # Always ask for name on startup
        self.speak(greeting)  # Speak greeting
        while True:  # Infinite loop
            user_input = self.listen()  # Listen for user input
            if user_input is None:  # If no input received
                continue  # Skip to next iteration
            if user_input.lower() in ['exit', 'quit', 'goodbye', 'bye']:  # Check for exit commands
                farewell = f"Goodbye, {self.user_name}! Have a wonderful day!" if self.user_name else "Goodbye! Have a great day!"  # Create farewell
                self.speak(farewell)  # Speak farewell
                self.save_user_profile()  # Save profile before exit
                break  # Exit loop
            response = self.process_input(user_input)  # Process input
            self.speak(response)  # Speak response

def main():  # Main function
    try:
        agent = EnhancedVoiceAgent()  # Create voice agent instance
        agent.run()  # Start conversation loop
    except KeyboardInterrupt:  # Handle Ctrl+C
        print(f"\n\n{Fore.YELLOW}👋 Voice agent stopped by user")  # Show stop message
    except Exception as e:  # Handle other errors
        print(f"\n{Fore.RED}❌ Error: {e}")  # Show error
        print("\nMake sure you have:")  # Troubleshooting tips
        print("1. Created a .env file with OPENAI_API_KEY")
        print("2. Installed all required packages")
        print("3. Working microphone connected")

if __name__ == "__main__":  # Check if running as main program
    main()  # Call main function