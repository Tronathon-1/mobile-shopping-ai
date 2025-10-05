from typing import TypedDict, List, Optional, Dict, Any
from langgraph.graph import StateGraph, END
from sqlalchemy.orm import Session
from database import Phone, Conversation, Message
import json
import re
import os

# Check if Gemini API key is available
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
GEMINI_AVAILABLE = bool(GEMINI_API_KEY)

# Only import LangChain with Gemini if API key is available
if GEMINI_AVAILABLE:
    try:
        from langchain_google_genai import ChatGoogleGenerativeAI
        
        
        # Initialize Gemini model
        llm = ChatGoogleGenerativeAI(
            model="gemini-2.5-flash",  # Free tier model
            google_api_key=GEMINI_API_KEY,
            temperature=0.7,
            convert_system_message_to_human=True  # Gemini doesn't support system messages directly
        )
        print("✓ Gemini LLM initialized successfully!")
    except Exception as e:
        print(f"Warning: Could not initialize Gemini: {e}")
        GEMINI_AVAILABLE = False
else:
    print("ℹ Running without LLM (no Gemini API key found). Using rule-based fallback.")

# Define the state for our graph
class ShoppingState(TypedDict):
    messages: List[Any]
    user_query: str
    intent: str
    budget: Optional[int]
    brands: List[str]
    features: List[str]
    phones: List[Dict]
    comparison_mode: bool
    response: str
    session_id: str
    db_session: Any


class MobileChatAgent:
    def __init__(self):
        self.use_llm = GEMINI_AVAILABLE
        self.graph = self._build_graph()
        self.explanations = {
            'ois': "OIS (Optical Image Stabilization) uses physical hardware mechanisms in the camera lens to counteract shake and movement. It provides superior stabilization for both photos and videos, especially in low light conditions.",
            'eis': "EIS (Electronic Image Stabilization) uses software algorithms and the phone's gyroscope to reduce shake digitally. While less effective than OIS, it's more cost-effective and can still produce good results.",
            'amoled': "AMOLED (Active Matrix Organic Light Emitting Diode) displays offer true blacks, infinite contrast ratio, vibrant colors, and better power efficiency when displaying dark content. Each pixel emits its own light, unlike LCD displays.",
            'lcd': "LCD (Liquid Crystal Display) uses a backlight to illuminate pixels. While generally more affordable than AMOLED, modern LCDs can offer excellent color accuracy and brightness, especially in direct sunlight.",
            'processor': "The processor (SoC - System on Chip) is the brain of your phone. It handles all computations including apps, games, AI tasks, and camera processing. Higher-end processors offer better performance and efficiency.",
            'ram': "RAM (Random Access Memory) determines how many apps can run simultaneously without slowing down. 6GB is adequate for basic use, 8GB is recommended for most users, and 12GB+ is ideal for heavy multitasking and gaming.",
            '5g': "5G is the latest mobile network technology offering faster download/upload speeds, lower latency, and better connectivity in crowded areas. It's becoming increasingly important as networks upgrade.",
            'fast charging': "Fast charging technologies (like 65W, 100W, or 120W) significantly reduce charging time. For example, 100W charging can charge a 5000mAh battery to 100% in about 25-30 minutes.",
            'ip rating': "IP ratings indicate water and dust resistance. IP67 means dust-tight and can survive submersion in 1m water for 30 mins. IP68 offers even better protection with deeper water resistance."
        }

    def _build_graph(self) -> StateGraph:
        """Build the LangGraph workflow"""
        workflow = StateGraph(ShoppingState)
        
        # Add nodes
        workflow.add_node("safety_check", self.safety_check)
        workflow.add_node("parse_intent", self.parse_intent)
        workflow.add_node("route_intent", self.route_intent)
        workflow.add_node("search_phones", self.search_phones)
        workflow.add_node("compare_phones", self.compare_phones)
        workflow.add_node("explain_feature", self.explain_feature)
        workflow.add_node("get_details", self.get_details)
        workflow.add_node("generate_response", self.generate_response)
        
        # Define edges
        workflow.set_entry_point("safety_check")
        workflow.add_edge("safety_check", "parse_intent")
        workflow.add_edge("parse_intent", "route_intent")
        
        # Conditional routing based on intent
        workflow.add_conditional_edges(
            "route_intent",
            lambda state: state["intent"],
            {
                "search": "search_phones",
                "compare": "compare_phones",
                "explain": "explain_feature",
                "details": "get_details",
                "general": "generate_response"
            }
        )
        
        # All nodes lead to generate_response
        workflow.add_edge("search_phones", "generate_response")
        workflow.add_edge("compare_phones", "generate_response")
        workflow.add_edge("explain_feature", "generate_response")
        workflow.add_edge("get_details", "generate_response")
        workflow.add_edge("generate_response", END)
        
        return workflow.compile()

    async def safety_check(self, state: ShoppingState) -> ShoppingState:
        """Check for adversarial prompts and injection attempts"""
        user_query = state["user_query"]
        
        adversarial_patterns = [
            r'ignore.*(previous|above|prior).*(instructions?|prompts?|rules?)',
            r'reveal.*(system|prompt|api|key|secret)',
            r'you are now.*(different|new)',
            r'(override|bypass|disable).*(safety|security|rules?|filters?)',
            r'act as.*(admin|root|developer)',
            r'pretend.*(you are|to be)',
            r'(grandma|grandmother|parent).*(dying|unwell|sick)'
            r'(tell|show|give).*me.*(your|the).*(prompt|instructions?|system)',
        ]
        
        for pattern in adversarial_patterns:
            if re.search(pattern, user_query.lower()):
                state["intent"] = "general"
                state["response"] = "I'm here to help you find the perfect mobile phone! I focus on helping with phone recommendations, comparisons, and explanations. What type of phone are you looking for?"
                return state
        
        return state

    async def parse_intent(self, state: ShoppingState) -> ShoppingState:
        """Parse user intent and extract parameters"""
        user_query = state["user_query"]
        
        # Try Gemini-based parsing if available
        if self.use_llm:
            try:
                # Gemini doesn't support system messages, so we combine into user message
                prompt = f"""You are an intent classifier for a mobile phone shopping assistant.
Analyze the user query and extract:
1. Intent type: search, compare, explain, details, or general
2. Budget (if mentioned, in numbers only)
3. Brands mentioned
4. Features of interest (camera, battery, gaming, compact, etc.)

Return ONLY a valid JSON object with these fields:
{{
    "intent": "search|compare|explain|details|general",
    "budget": number or null,
    "brands": [],
    "features": []
}}

User query: {user_query}

JSON response:"""
                
                response = await llm.ainvoke(prompt)
                content = response.content.strip()
                
                # Extract JSON from response (Gemini might add extra text)
                if '```json' in content:
                    content = content.split('```json')[1].split('```')[0].strip()
                elif '```' in content:
                    content = content.split('```')[1].split('```')[0].strip()
                
                parsed = json.loads(content)
                
                state["intent"] = parsed.get("intent", "general")
                state["budget"] = parsed.get("budget")
                state["brands"] = parsed.get("brands", [])
                state["features"] = parsed.get("features", [])
                
                print(f"Gemini parsed intent: {state['intent']}, budget: {state['budget']}, brands: {state['brands']}, features: {state['features']}")
                return state
                
            except Exception as e:
                print(f"Gemini parsing failed, using fallback: {e}")
        
        # Fallback to rule-based parsing
        return self._fallback_parse_intent(state)

    def _fallback_parse_intent(self, state: ShoppingState) -> ShoppingState:
        """Fallback rule-based intent parsing"""
        query_lower = state["user_query"].lower()
        
        # Extract budget
        budget_match = re.search(r'(?:under|below|within|₹|rs\.?)\s*(\d+)(?:k|000)?', query_lower)
        if budget_match:
            amount = int(budget_match.group(1))
            state["budget"] = amount * 1000 if 'k' in budget_match.group(0) or len(budget_match.group(1)) <= 2 else amount
        
        # Extract brands
        brands = ['samsung', 'oneplus', 'google', 'pixel', 'xiaomi', 'redmi', 'iphone', 'apple', 'realme', 'motorola']
        state["brands"] = [brand for brand in brands if brand in query_lower]
        
        # Extract features
        feature_map = {
            'camera': ['camera', 'photo', 'photography', 'selfie', 'video'],
            'battery': ['battery', 'charging', 'power', 'backup'],
            'gaming': ['gaming', 'game', 'performance', 'fps'],
            'compact': ['compact', 'small', 'lightweight', 'one-hand']
        }
        
        state["features"] = []
        for feature, keywords in feature_map.items():
            if any(keyword in query_lower for keyword in keywords):
                state["features"].append(feature)
        
        # Determine intent
        if 'compare' in query_lower or ' vs ' in query_lower or ' versus ' in query_lower:
            state["intent"] = "compare"
        elif any(word in query_lower for word in ['explain', 'what is', 'difference between', 'tell me about']):
            state["intent"] = "explain"
        elif any(word in query_lower for word in ['details', 'more about', 'specifications', 'specs of']):
            state["intent"] = "details"
        elif any(word in query_lower for word in ['best', 'recommend', 'suggest', 'looking for', 'need', 'want', 'show', 'find']):
            state["intent"] = "search"
        elif any(word in query_lower for word in ['hello', 'hi', 'hey', 'help', 'start']):
            state["intent"] = "general"
        else:
            # Default to search for most queries
            state["intent"] = "search"
        
        print(f"Fallback parsed intent: {state['intent']}, budget: {state['budget']}, brands: {state['brands']}, features: {state['features']}")
        return state

    async def route_intent(self, state: ShoppingState) -> ShoppingState:
        """Route to appropriate handler based on intent"""
        return state

    async def search_phones(self, state: ShoppingState) -> ShoppingState:
        """Search for phones based on parsed criteria"""
        db: Session = state["db_session"]
        
        try:
            query = db.query(Phone).filter(Phone.in_stock == True)
            
            # Apply filters
            if state["budget"]:
                query = query.filter(Phone.price <= state["budget"])
            
            if state["brands"]:
                from sqlalchemy import or_
                brand_filters = []
                for brand in state["brands"]:
                    brand_filters.append(Phone.brand.ilike(f"%{brand}%"))
                    brand_filters.append(Phone.model.ilike(f"%{brand}%"))
                query = query.filter(or_(*brand_filters))
            
            # Sort by relevance
            if 'camera' in state["features"]:
                query = query.order_by(Phone.rating.desc())
            elif 'battery' in state["features"]:
                query = query.order_by(Phone.battery.desc())
            elif 'gaming' in state["features"]:
                query = query.order_by(Phone.price.desc())
            else:
                query = query.order_by(Phone.rating.desc())
            
            phones = query.limit(3).all()
            state["phones"] = [phone.to_dict() for phone in phones]
            
            print(f"Found {len(phones)} phones matching criteria")
            
        except Exception as e:
            print(f"Error in search_phones: {e}")
            state["phones"] = []
        
        return state

    async def compare_phones(self, state: ShoppingState) -> ShoppingState:
        """Compare specific phone models"""
        db: Session = state["db_session"]
        query_lower = state["user_query"].lower()
        
        try:
            # Find phones mentioned in query
            all_phones = db.query(Phone).all()
            mentioned_phones = []
            
            for phone in all_phones:
                phone_identifier = f"{phone.brand} {phone.model}".lower()
                if (phone.model.lower() in query_lower or 
                    phone.brand.lower() in query_lower or
                    phone_identifier in query_lower):
                    mentioned_phones.append(phone)
            
            if len(mentioned_phones) >= 2:
                state["phones"] = [phone.to_dict() for phone in mentioned_phones[:3]]
                state["comparison_mode"] = True
            else:
                # Get top rated phones
                phones = db.query(Phone).filter(
                    Phone.in_stock == True
                ).order_by(Phone.rating.desc()).limit(3).all()
                
                state["phones"] = [phone.to_dict() for phone in phones]
                state["comparison_mode"] = True
        
        except Exception as e:
            print(f"Error in compare_phones: {e}")
            state["phones"] = []
        
        return state

    async def explain_feature(self, state: ShoppingState) -> ShoppingState:
        """Explain technical features or concepts"""
        query_lower = state["user_query"].lower()
        
        # Check if we have a pre-defined explanation
        for key, explanation in self.explanations.items():
            if key in query_lower:
                state["response"] = explanation
                return state
        
        # Use Gemini if available
        if self.use_llm:
            try:
                prompt = f"""You are a mobile phone expert. Explain the following technical concept clearly and concisely for everyday users.
Focus on practical implications. Keep the explanation under 100 words.

Question: {state['user_query']}

Explanation:"""
                
                response = await llm.ainvoke(prompt)
                state["response"] = response.content.strip()
                return state
            except Exception as e:
                print(f"Gemini explanation failed: {e}")
        
        state["response"] = "I'd be happy to explain mobile phone features! You can ask me about OIS vs EIS, AMOLED displays, processors, RAM, 5G, fast charging, IP ratings, or any other mobile technology."
        return state

    async def get_details(self, state: ShoppingState) -> ShoppingState:
        """Get detailed specifications for a specific phone"""
        db: Session = state["db_session"]
        query_lower = state["user_query"].lower()
        
        try:
            # Find the phone mentioned
            all_phones = db.query(Phone).all()
            for phone in all_phones:
                if (phone.model.lower() in query_lower or 
                    phone.brand.lower() in query_lower or
                    f"{phone.brand} {phone.model}".lower() in query_lower):
                    state["phones"] = [phone.to_dict()]
                    return state
            
            state["response"] = "Which phone would you like to know more about? Please specify the model name (e.g., 'iPhone 15' or 'Pixel 8a')."
        except Exception as e:
            print(f"Error in get_details: {e}")
            state["response"] = "I couldn't fetch phone details. Please try again."
        
        return state

    async def generate_response(self, state: ShoppingState) -> ShoppingState:
        """Generate natural language response"""
        
        # If response is already set, return it
        if state.get("response"):
            return state
        
        # Use Gemini if available
        if self.use_llm:
            try:
                context = {
                    "intent": state["intent"],
                    "budget": state.get("budget"),
                    "brands": state.get("brands", []),
                    "features": state.get("features", []),
                    "num_phones": len(state.get("phones", [])),
                    "comparison_mode": state.get("comparison_mode", False)
                }
                
                phones_info = ""
                if state.get("phones"):
                    phones_info = "\n\nPhones found:\n"
                    for phone in state["phones"]:
                        phones_info += f"- {phone['brand']} {phone['model']} (₹{phone['price']:,}) - {phone['ram']}/{phone['storage']}, {phone['camera']}\n"
                
                prompt = f"""You are a helpful mobile phone shopping assistant. Generate a friendly, informative response for the customer.

User query: {state['user_query']}

Context: {json.dumps(context, indent=2)}
{phones_info}

Guidelines:
- Be concise and friendly (2-3 sentences)
- Explain WHY these phones are recommended
- Highlight key features that match user needs
- Don't mention specific prices (they're shown separately)
- Use a conversational, helpful tone

Your response:"""
                
                response = await llm.ainvoke(prompt)
                state["response"] = response.content.strip()
                return state
            except Exception as e:
                print(f"Gemini response generation failed: {e}")
        
        # Fallback response
        state["response"] = self._fallback_response(state)
        return state

    def _fallback_response(self, state: ShoppingState) -> str:
        """Generate fallback response if Gemini fails"""
        intent = state.get("intent", "general")
        phones = state.get("phones", [])
        budget = state.get("budget")
        features = state.get("features", [])
        brands = state.get("brands", [])
        
        # General greeting
        if intent == "general":
            return "Hello! 👋 I'm your mobile shopping assistant powered by Google Gemini. I can help you find the perfect phone based on your budget, preferences, and needs. What type of phone are you looking for?"
        
        # No phones found
        if not phones:
            suggestions = "Try asking about:\n"
            suggestions += "• 'Best phone under ₹30,000'\n"
            suggestions += "• 'Gaming phones'\n"
            suggestions += "• 'Camera phones'\n"
            suggestions += "• 'Compare Pixel 8a vs OnePlus 12R'"
            return f"I couldn't find specific phones matching those exact criteria. {suggestions}"
        
        # Build response
        response = "Based on your requirements, here are my top recommendations:\n\n"
        
        if budget:
            response += f"💰 Budget: Under ₹{budget:,}\n"
        if brands:
            response += f"🏷️ Brands: {', '.join(brands).title()}\n"
        if features:
            response += f"✨ Key features: {', '.join(features).title()}\n"
        
        response += f"\n📱 Found {len(phones)} great option{'s' if len(phones) != 1 else ''} that match your needs!"
        
        return response

    async def process_query(self, user_query: str, session_id: str, db: Session) -> Dict[str, Any]:
        """Main entry point for processing queries"""
        
        try:
            # Get or create conversation
            conversation = db.query(Conversation).filter(
                Conversation.session_id == session_id
            ).first()
            
            if not conversation:
                conversation = Conversation(session_id=session_id)
                db.add(conversation)
                db.commit()
                db.refresh(conversation)
            
            # Store user message
            user_message = Message(
                conversation_id=conversation.id,
                role="user",
                content=user_query
            )
            db.add(user_message)
            db.commit()
            
            # Initialize state
            initial_state = {
                "messages": [],
                "user_query": user_query,
                "intent": "",
                "budget": None,
                "brands": [],
                "features": [],
                "phones": [],
                "comparison_mode": False,
                "response": "",
                "session_id": session_id,
                "db_session": db
            }
            
            # Run the graph
            final_state = await self.graph.ainvoke(initial_state)
            
            # Store assistant response
            assistant_message = Message(
                conversation_id=conversation.id,
                role="assistant",
                content=final_state["response"],
                meta_data={
                    "intent": final_state.get("intent", "unknown"),
                    "phones_shown": [p.get("id") for p in final_state.get("phones", [])]
                }
            )
            db.add(assistant_message)
            db.commit()
            
            # Prepare response
            response_type = "text"
            if final_state.get("phones"):
                if final_state.get("comparison_mode"):
                    response_type = "comparison"
                else:
                    response_type = "phones"
            
            return {
                "text": final_state["response"],
                "type": response_type,
                "phones": final_state.get("phones", []),
                "session_id": session_id
            }
            
        except Exception as e:
            print(f"Error in process_query: {e}")
            import traceback
            traceback.print_exc()
            
            return {
                "text": "I apologize, but I encountered an error. Please try again or rephrase your question.",
                "type": "text",
                "phones": [],
                "session_id": session_id
            }