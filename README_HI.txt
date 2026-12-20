SKY AI AGENT — Open-source model starter (mobile-first)

इस पैकेज में:
- frontend/: मोबाइल PWA इंटरफेस
- backend/: चार भूमिकाओं का API orchestrator
- मॉडल डिफॉल्ट: OpenRouter free-model router (openrouter/free)

महत्वपूर्ण सच्चाई:
- OpenRouter के free model endpoints पर सीमाएँ होती हैं (वर्तमान Free tier में 50 API requests/day; limits बदल सकती हैं).
- एक मिशन में 4 model calls होती हैं, इसलिए लगभग 12 पूर्ण मिशन/दिन तक की सैद्धांतिक सीमा मानें; वास्तविक सीमा provider/model limits पर निर्भर करेगी.
- Free models हमेशा उपलब्ध या तेज़ नहीं होते.
- मॉडल open-weight हैं; OpenRouter खुद open-source inference server नहीं है.
- Hugging Face Inference Providers के Free users को वर्तमान docs के अनुसार सामान्यतः included monthly credits नहीं मिलते.
- यह starter वास्तविक चार चरणों का AI workflow करता है, लेकिन मोबाइल/PC पर क्लिक, फाइल एक्सेस, कॉल या स्वत: डिवाइस कंट्रोल नहीं करता.
- API key को frontend में कभी न रखें. केवल backend host के Environment Variables में रखें.

मोबाइल से सेटअप का क्रम:
1) OpenRouter पर account बनाएं: https://openrouter.ai/
2) API key बनाएं: https://openrouter.ai/keys
3) GitHub पर account बनाएं: https://github.com/
4) इस ZIP को extract करें और backend तथा frontend folders को अलग-अलग GitHub repositories में upload करें.
5) Backend को ऐसे Python hosting provider पर deploy करें जो FastAPI/ASGI और environment variables सपोर्ट करे. Provider का free plan/availability बदल सकता है; deploy करने से पहले pricing जांचें.
6) Backend service में Environment Variables जोड़ें:
   OPENROUTER_API_KEY = आपकी secret key
   OPENROUTER_MODEL = openrouter/free
   APP_URL = आपका frontend HTTPS URL
7) Deploy होने पर https://YOUR-BACKEND/api/health खोलें. key_configured true दिखना चाहिए.
8) Frontend folder को HTTPS static hosting पर deploy करें (जैसे GitHub Pages/Netlify/Vercel; वर्तमान free limits जांचें).
9) SKY AI AGENT खोलें, Backend URL में अपना backend URL डालें और Save/Change करें.
10) Android Chrome के ⋮ menu से "Add to Home screen" / "Install app" चुनें.

सुरक्षा:
- API key, passwords या private customer data prompts में न डालें.
- Backend में production से पहले CORS allow_origins को अपने frontend domain तक सीमित करें.
- Public repository में .env या API key upload न करें.
- AI के सुझावों की जाँच करें; संवेदनशील या वास्तविक PC actions पर human approval रखें.

API endpoints:
GET /api/health
POST /api/mission  {"task":"..."}
