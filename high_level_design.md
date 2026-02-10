# High Level Design (HLD)
## Smart Event Management Platform

**Version:** 2.0  
**Last Updated:** February 10, 2026  
**Document Owner:** Principal Software Architect  
**Status:** Production-Ready Design

---

## 1. Project Overview

### 1.1 Problem Summary

Modern events face critical operational and experiential challenges:

- **Discovery Problem**: Attendees struggle to identify relevant sessions from crowded schedules, leading to poor session selection and wasted time
- **Capacity Management**: Session overcrowding creates negative experiences and safety concerns
- **Networking Inefficiency**: Random, awkward networking yields low-value connections and missed opportunities
- **Operational Complexity**: Organizers manually juggle registrations, payments, scheduling conflicts, and real-time logistics
- **Engagement Gap**: Passive attendance without interaction, Q&A, or personalized guidance
- **Accessibility Barriers**: Physical and cognitive accessibility needs often ignored

**Core Insight**: Events generate rich contextual data (attendee profiles, session content, spatial layout, real-time state) but lack intelligent systems to transform this data into actionable guidance for both attendees and organizers.

### 1.2 Vision & Goals

**Vision Statement**: Build the world's first truly intelligent event platform that combines operational excellence with AI-powered personalization, making every event feel custom-tailored to each participant while giving organizers superhuman coordination capabilities.

**Primary Goals**:
1. **Operational Excellence**: Reduce organizer workload by 70% through automation and intelligent tooling
2. **Attendee Satisfaction**: Increase session relevance scores by 60% via AI recommendations
3. **Network Quality**: Generate 3x more meaningful professional connections through smart matching
4. **Accessibility First**: Achieve WCAG 2.2 Level AA compliance with innovative hands-free controls
5. **Offline Resilience**: Enable 100% core functionality without internet connectivity
6. **Production Quality**: Deploy a system that can scale from 50 to 50,000 attendees without architectural changes

**Success Metrics**:
- Session attendance optimization (reduce empty seats by 40%)
- Net Promoter Score > 70 for both organizers and attendees
- Time-to-value: Organizer creates first event in < 15 minutes
- Mobile-first: 80%+ traffic from mobile/PWA

### 1.3 Target Users & Personas

#### Persona 1: Sarah - Conference Organizer
- **Role**: Event Director at tech conference company
- **Pain Points**: Manual coordination, last-minute changes, scattered tools
- **Needs**: Single dashboard, automated communications, real-time insights
- **Tech Savvy**: Medium-High
- **Volume**: Manages 5-10 events/year, 500-2000 attendees each

#### Persona 2: Ahmed - Tech Conference Attendee
- **Role**: Senior Software Engineer seeking career growth
- **Pain Points**: FOMO, irrelevant sessions, failed networking attempts
- **Needs**: Personalized agenda, conversation starters, professional connections
- **Tech Savvy**: High
- **Behavior**: Checks phone 50+ times during event, values efficiency

#### Persona 3: Maria - Healthcare Expo Exhibitor
- **Role**: Sales Director at medical device company
- **Pain Points**: Low booth traffic, unqualified leads, poor ROI tracking
- **Needs**: Targeted visitor recommendations, lead capture, booth analytics
- **Tech Savvy**: Medium
- **Goals**: Generate 100+ qualified leads per event

#### Persona 4: James - Event Operations Staff
- **Role**: Part-time check-in coordinator
- **Pain Points**: Manual processes, printer failures, attendee confusion
- **Needs**: Simple mobile tools, offline capability, clear instructions
- **Tech Savvy**: Low-Medium
- **Context**: Works 2-3 events/month, minimal training time

### 1.4 Non-Goals / Out of Scope

**Explicitly NOT Building**:
- ❌ Full event ticketing marketplace (not competing with Eventbrite's discovery)
- ❌ Streaming/virtual event platform (hybrid events phase 2)
- ❌ Deep CRM integration (basic export only)
- ❌ Financial reconciliation/accounting (payment collection only)
- ❌ Venue booking/management
- ❌ Catering/hospitality services
- ❌ Custom mobile app compilation (PWA only)
- ❌ Video recording/production tools
- ❌ Social media management suite

**Phase 2 Considerations** (acknowledged but deferred):
- White-label solutions for enterprise clients
- Mobile native apps (iOS/Android)
- Advanced analytics/BI dashboards
- Sponsorship management workflow
- Multi-language support (English-first)

---

## 2. Functional Feature Breakdown

### 2.1 Core Features (Must-Have - P0)

#### F1: Multi-Tenant Event Management System
**Description**: Complete event lifecycle management with role-based access control

**Key Capabilities**:
- Event creation wizard (name, dates, venue, capacity, pricing tiers)
- Multi-role access: Super Admin, Organizer, Staff, Attendee
- Tenant isolation (data, users, configurations)
- Event duplication/templating
- Real-time dashboard (registrations, revenue, capacity, check-ins)
- Organizer analytics (attendee demographics, session popularity, revenue trends)

**Technical Requirements**:
- Row-level security for data isolation
- Hierarchical role system with inheritance
- Audit logging for all admin actions

#### F2: Intelligent Registration & Ticketing System
**Description**: Dynamic pricing with automated workflows

**Key Capabilities**:
- Time-based pricing tiers (early bird, regular, late)
- Group discounts (volume-based rules engine)
- Automated waitlist management
- QR code generation (unique per attendee)
- Email confirmations with calendar attachments (.ics)
- Payment processing (Stripe/PayPal sandbox)
- Excel/CSV export of registrations
- Custom form fields per event

**Business Logic**:
```
IF registration_count >= capacity THEN
  status = 'waitlist'
  trigger automated_notification
ELSIF current_date > early_bird_end THEN
  price = regular_price
ELSIF group_size >= 5 THEN
  apply discount_percentage
```

#### F3: Interactive Venue Floor Plan System
**Description**: Visual spatial management with real-time capacity tracking

**Key Capabilities**:
- SVG-based drag-and-drop floor plan editor
- Object library (chairs, tables, stages, booths, exits, restrooms)
- Real-time capacity visualization (green/yellow/red states)
- Click-to-view metadata (booth company info, session details)
- Attendee view (zoomable, searchable floor plan)
- Accessibility annotations (wheelchair access, quiet zones)
- Export/print floor plans

**Technical Approach**:
- Canvas/SVG hybrid rendering
- WebSocket-driven capacity updates
- Spatial indexing for fast lookups
- Mobile-optimized touch controls

#### F4: Progressive Web App (PWA)
**Description**: Installable, offline-capable web application

**Key Capabilities**:
- Add to home screen (Android, iOS, Desktop)
- Offline-first architecture (service workers)
- Background sync when connectivity restored
- Push notifications (session reminders, updates)
- Camera access (QR scanning, business card OCR)
- Meets PWA checklist (manifest, HTTPS, responsive, fast)

**Offline Capabilities**:
- ✅ View personal agenda
- ✅ QR check-in (syncs later)
- ✅ Access floor plans
- ✅ View saved contacts
- ❌ Live session updates (graceful degradation)

#### F5: Advanced Search & Discovery
**Description**: Elasticsearch-powered intelligent search

**Key Capabilities**:
- Federated search (people, sessions, exhibitors, venues)
- Fuzzy matching & autocomplete
- Filter facets (date, track, industry, company)
- Search result ranking (relevance + personalization)
- Recent searches & popular queries
- Keyword highlighting
- Voice search support (Web Speech API)

**Ranking Algorithm**:
```
score = (
  text_relevance * 0.4 +
  user_interest_match * 0.3 +
  popularity_boost * 0.2 +
  recency_factor * 0.1
)
```

#### F6: Real-Time Session Management
**Description**: Dynamic scheduling with conflict detection

**Key Capabilities**:
- Drag-and-drop calendar interface (FullCalendar.js)
- Speaker conflict detection (double-booking prevention)
- Room capacity management
- Automated waitlist notifications
- Session capacity alerts (75%, 90%, 100%)
- WebSocket real-time updates across all clients
- Session check-in tracking

**Conflict Resolution**:
- Speaker availability matrix
- Room/time slot grid validation
- Automatic alternative suggestions

#### F7: Interactive Engagement Tools
**Description**: Real-time audience participation features

**Key Capabilities**:
- **Live Polls**: Create during session, real-time vote aggregation, visual results
- **Q&A Module**: Attendee submissions, upvoting, moderator queue, approved questions display
- **Networking Tools**: 
  - Business card scanning (OCR via Tesseract.js)
  - Digital business card exchange (QR codes)
  - Contact export (vCard format)
- **Session Notes**: Personal note-taking with session timestamps
- **Calendar Integration**: Export agenda to Google/Outlook/Apple Calendar

**Technical Stack**:
- WebSockets for real-time polling
- Redis for vote counting
- Canvas API for card scanning

#### F8: Custom Badge Designer
**Description**: WYSIWYG badge creation and printing

**Key Capabilities**:
- Drag-and-drop designer (name, company, role, QR, logo)
- Template library (conference, expo, workshop)
- Live preview
- Batch generation
- PDF export (print-ready, A4/Letter)
- Variable data printing (merge fields)

**Design Elements**:
- Text (fonts, sizes, colors)
- QR code (attendee ID, session access)
- Images (logos, photos)
- Shapes (borders, backgrounds)

### 2.2 Accessibility & Multimodal Interaction (P0)

#### F9: Voice Command System
**Description**: Hands-free navigation via speech recognition

**Key Commands**:
- "Show my agenda"
- "Find AI sessions"
- "Navigate to Hall B"
- "What's next on my schedule?"
- "Add session to my agenda"

**Technical Implementation**:
- Web Speech API (Chrome, Edge, Safari)
- Wake word: "Hey EventBot"
- Intent classification (simple rule-based + fuzzy matching)
- Fallback to text search

#### F10: Screen Reader & Keyboard Support
**Description**: WCAG 2.2 Level AA compliance

**Key Features**:
- Semantic HTML5 structure
- ARIA labels on all interactive elements
- Focus management (trap, restore)
- Skip navigation links
- Keyboard shortcuts (customizable)
- High contrast mode toggle
- Text resizing (up to 200%)

#### F11: Text-to-Speech Announcements
**Description**: Audio announcements for visual-impaired users

**Use Cases**:
- Session start notifications
- Urgent venue updates
- Navigation instructions
- Poll results

**Technical**: Web Speech Synthesis API

#### F12: Gesture Control (Hands-Free Navigation)
**Description**: Computer vision-powered touchless interaction

**Gestures Supported**:
- ✋ Open palm: Next page
- 👍 Thumbs up: Confirm/Like
- ☝️ Point: Select item
- 🤏 Pinch: Zoom floor plan
- 👋 Wave: Activate voice mode

**Technical Stack**:
- TensorFlow.js + MediaPipe Hands
- Webcam access (permission-gated)
- Gesture classification model
- Latency target: <100ms (real-time feel)
- Fallback: Always keyboard/touch available

**Performance Optimization**:
- Model runs client-side (privacy + speed)
- GPU acceleration via WebGL
- Gesture throttling (prevent accidental triggers)

### 2.3 AI/ML Features (High Impact - P0)

#### F13: AI-Powered Networking Recommendations
**Description**: LinkedIn-style professional matchmaking

**Algorithm**:
```
similarity_score = (
  industry_match * 0.25 +
  interest_overlap * 0.30 +
  career_stage_compatibility * 0.20 +
  session_attendance_overlap * 0.15 +
  networking_goals_alignment * 0.10
)
```

**Data Inputs**:
- Registration form (industry, role, interests)
- Session registrations
- Stated networking goals
- Company size/type

**Output**:
- Top 10 recommended connections
- Match score (0-100)
- Conversation starters ("Both interested in AI Healthcare")
- Mutual connections (if applicable)

**Privacy**: Opt-in only, users control visibility

#### F14: Event Chatbot (RAG-Based)
**Description**: Contextual question-answering assistant

**Capabilities**:
- Event-specific knowledge (schedules, speakers, venue)
- Natural language understanding
- Multi-turn conversations
- Contextual follow-ups

**Example Interactions**:
```
User: "Where is Hall B?"
Bot: "Hall B is on the 2nd floor, east wing. [Floor Plan Link]"

User: "When is the keynote?"
Bot: "The keynote 'Future of AI' is tomorrow at 9:00 AM in Main Auditorium with Dr. Sarah Chen."

User: "Who is speaking about Flutter?"
Bot: "3 sessions mention Flutter: [List with times and speakers]"
```

**Technical Approach**:
- Vector embeddings (GoogleGenerativeAIEmbeddings with model "models/text-embedding-004")
- Vector DB (Faiss/ChromaDB)
- LLM: HuggingFace (HuggingFaceEndpoint with repo_id "meta-llama/Llama-4-Maverick-17B-128E-Instruct", task "conversational")
- RAG pipeline via LangChain: Retrieve top-k docs → inject into prompt → generate answer
- LangGraph for complex multi-step reasoning workflows (if needed)
- Rate limiting: 20 queries/user/hour

**Data Sources**:
- Event metadata (schedule, venue, speakers)
- Session descriptions
- FAQ content
- Real-time updates (pushed to vector store)

#### F15: Personalized Agenda Generator
**Description**: AI builds optimal daily schedule

**Inputs**:
- User interests (weighted)
- Session topics/descriptions
- User's past session ratings (if available)
- Time constraints (lunch breaks, walking time)

**Algorithm**:
1. Score all sessions (interest match + popularity)
2. Solve constraint satisfaction problem:
   - No time conflicts
   - Include travel time (5-10 min between rooms)
   - Respect user preferences (morning person, prefer shorter sessions)
3. Rank top N schedules
4. Present best option + alternatives

**Output**:
- Full-day agenda (with buffer time)
- Reasoning ("Selected because you're interested in AI, Healthcare")
- Alternative options if user disagrees

#### F16: Session Recommendation Engine
**Description**: Collaborative filtering + content-based hybrid

**Approach**:
```
Collaborative: "Users who attended X also attended Y"
Content-Based: "Session Z matches your interests in [AI, Flutter]"
Hybrid Score: 0.6 * collaborative + 0.4 * content_based
```

**Features**:
- Trending sessions (velocity-based)
- "Because you attended X" recommendations
- Real-time popularity signals
- Cold start handling (use content-based for new users)

**Display**:
- Session detail page: "You might also like..."
- Home feed: "Trending now"
- Post-session: "Next recommended session in 15 min"

### 2.4 Secondary/Supporting Features (P1)

#### F17: Check-In System
- QR code scanning (camera or dedicated scanner)
- Manual check-in (name search)
- Badge printing integration
- Check-in analytics dashboard

#### F18: Communication System
- Email notifications (transactional)
- Push notifications (PWA)
- In-app announcements
- SMS for critical updates (Twilio)

#### F19: Exhibitor Management
- Booth assignment
- Lead capture app
- Exhibitor portal (analytics)
- Digital collateral library

#### F20: Feedback & Surveys
- Post-session ratings
- Event-wide NPS survey
- Speaker evaluations
- Sentiment analysis (text feedback)

### 2.5 Nice-to-Have / Future Features (P2)

- Multi-language support (i18n)
- Social media integration (share agenda, live tweeting)
- Gamification (leaderboards, badges, challenges)
- Networking lounge (virtual rooms)
- AR wayfinding (mobile camera overlay)
- Session recording/replay
- Sponsor analytics dashboard
- Advanced BI (cohort analysis, retention)

### 2.6 Feature Dependency Mapping

```
Foundation Layer (Build First):
├── Multi-Tenant System (F1)
├── Authentication & Authorization
└── Database Schema

Core Event Operations:
├── Registration System (F2) → depends on F1
├── Session Management (F6) → depends on F1
└── Badge Designer (F8) → depends on F2

User Experience:
├── PWA Infrastructure (F4) → depends on F1, F2
├── Floor Plan (F3) → depends on F1
├── Search (F5) → depends on F1, F2, F6
└── Engagement Tools (F7) → depends on F6

AI/ML Pipeline:
├── Chatbot (F14) → depends on F1, F6 (data sources)
├── Networking Recs (F13) → depends on F2 (user data)
├── Agenda Generator (F15) → depends on F6, F13
└── Session Recs (F16) → depends on F6

Accessibility:
├── Voice Commands (F9) → depends on F5 (search integration)
├── Gesture Control (F12) → parallel development
└── Screen Reader Support (F10) → ongoing

Critical Path:
F1 → F2 → F4 → F6 → F5 → F13/F14/F15
```

---

## 3. System Architecture

### 3.1 High-Level Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                         CLIENT LAYER                             │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐          │
│  │   Next.js    │  │     PWA      │  │  Mobile Web  │          │
│  │   Web App    │  │ Service Wrkr │  │   (Safari)   │          │
│  └──────────────┘  └──────────────┘  └──────────────┘          │
└────────────┬────────────────┬────────────────┬──────────────────┘
             │                │                │
             │ HTTPS/WSS      │ IndexedDB      │ WebRTC (Gestures)
             │                │                │
┌────────────▼────────────────▼────────────────▼──────────────────┐
│                      API GATEWAY LAYER                           │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │  Django REST Framework + Django Channels (WebSockets)    │   │
│  │  - Rate Limiting (Django Ratelimit + Redis)              │   │
│  │  - Auth Middleware (JWT Validation - djangorestframework-│   │
│  │    simplejwt)                                            │   │
│  │  - Request Routing                                       │   │
│  └──────────────────────────────────────────────────────────┘   │
└────────────┬────────────────┬────────────────┬──────────────────┘
             │                │                │
      REST API            WebSocket         Internal Services
             │                │                │
┌────────────▼────────────────▼────────────────▼──────────────────┐
│                  BACKEND MICROSERVICES LAYER                     │
│                        (Django Services)                         │
│  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐ │
│  │  Event Service  │  │  User Service   │  │ Session Service │ │
│  │  (Django App)   │  │  (Django App)   │  │  (Django App)   │ │
│  └─────────────────┘  └─────────────────┘  └─────────────────┘ │
│                                                                   │
│  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐ │
│  │ Payment Service │  │ Notification Svc│  │  Search Service │ │
│  │  (Stripe SDK)   │  │  (Celery+Redis) │  │ (Elasticsearch) │ │
│  └─────────────────┘  └─────────────────┘  └─────────────────┘ │
│                                                                   │
│  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐ │
│  │ Realtime Svc    │  │  Analytics Svc  │  │   File Service  │ │
│  │ (Django Channels│  │  (ClickHouse)   │  │  (S3/R2)        │ │
│  │  + Socket.io)   │  │                 │  │                 │ │
│  └─────────────────┘  └─────────────────┘  └─────────────────┘ │
└────────────┬────────────────┬────────────────┬──────────────────┘
             │                │                │
┌────────────▼────────────────▼────────────────▼──────────────────┐
│                         AI/ML LAYER                              │
│  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐ │
│  │  RAG Pipeline   │  │  Recommendation │  │  OCR Service    │ │
│  │  (LangChain)    │  │     Engine      │  │  (Tesseract.js) │ │
│  │  HuggingFace    │  │  (TensorFlow)   │  │  (Client-side)  │ │
│  │  Llama-4        │  │                 │  │                 │ │
│  └─────────────────┘  └─────────────────┘  └─────────────────┘ │
│                                                                   │
│  ┌─────────────────┐  ┌─────────────────┐                       │
│  │  Vector Store   │  │  Gesture Model  │                       │
│  │  (Faiss/        │  │  (MediaPipe)    │                       │
│  │   ChromaDB)     │  │  (TensorFlow.js)│                       │
│  └─────────────────┘  └─────────────────┘                       │
└────────────┬────────────────┬────────────────┬──────────────────┘
             │                │                │
┌────────────▼────────────────▼────────────────▼──────────────────┐
│                      DATA PERSISTENCE LAYER                      │
│  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐ │
│  │   PostgreSQL    │  │     Redis       │  │  Elasticsearch  │ │
│  │  (Primary DB)   │  │  (Upstash)      │  │   (Elastic.co)  │ │
│  │  - Events       │  │  - Sessions     │  │  - Search Index │ │
│  │  - Users        │  │  - Cache        │  │  - Logs         │ │
│  │  - Sessions     │  │  - Celery Queue │  │                 │ │
│  └─────────────────┘  └─────────────────┘  └─────────────────┘ │
│                                                                   │
│  ┌─────────────────┐  ┌─────────────────┐                       │
│  │  Object Storage │  │   ClickHouse    │                       │
│  │  (Cloudflare R2)│  │  (Analytics DB) │                       │
│  │  - Images       │  │  - Event Logs   │                       │
│  │  - Floor Plans  │  │  - Metrics      │                       │
│  └─────────────────┘  └─────────────────┘                       │
└───────────────────────────────────────────────────────────────────┘
             │                │                │
┌────────────▼────────────────▼────────────────▼──────────────────┐
│                   THIRD-PARTY SERVICES                           │
│  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐ │
│  │     Stripe      │  │     SendGrid    │  │     Twilio      │ │
│  │   (Payments)    │  │    (Email)      │  │     (SMS)       │ │
│  └─────────────────┘  └─────────────────┘  └─────────────────┘ │
│                                                                   │
│  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐ │
│  │     Sentry      │  │   LogRocket     │  │  PostHog        │ │
│  │ (Error Track)   │  │  (Session Rep)  │  │  (Analytics)    │ │
│  └─────────────────┘  └─────────────────┘  └─────────────────┘ │
└───────────────────────────────────────────────────────────────────┘
```

### 3.2 Logical Component Breakdown

#### Frontend Components (Next.js 14 + React 18)

**Core Pages**:
- `/` - Landing page
- `/events` - Event discovery
- `/events/[id]` - Event details + registration
- `/events/[id]/dashboard` - Organizer dashboard
- `/events/[id]/agenda` - Attendee schedule
- `/events/[id]/floor-plan` - Interactive map
- `/events/[id]/networking` - Connection recommendations
- `/events/[id]/sessions/[sessionId]` - Session details + live interaction
- `/profile` - User profile management

**Shared Components**:
- `<Header />` - Navigation + user menu
- `<SearchBar />` - Federated search
- `<QRScanner />` - Camera-based scanning
- `<VoiceCommand />` - Speech recognition UI
- `<GestureOverlay />` - Hands visualization
- `<Chatbot />` - AI assistant widget
- `<NotificationCenter />` - Push notifications
- `<OfflineIndicator />` - Network status

**State Management**:
- Zustand for global state (user, current event, theme)
- React Query for server state (caching, optimistic updates)
- Context API for feature flags

#### Backend Services (Python Django + Django REST Framework)

**Event Service (Django App)**:
- CRUD operations for events
- Tenant management
- Dashboard analytics aggregation
- Models: Event, Tenant, EventSettings
- Serializers: EventSerializer, TenantSerializer
- ViewSets: EventViewSet with permission classes

**User Service (Django App)**:
- Authentication (JWT via djangorestframework-simplejwt)
- Authorization (Django permissions + custom RBAC)
- Profile management
- Networking preferences
- Models: CustomUser, UserProfile, UserPreferences
- Views: UserRegistration, UserLogin, ProfileUpdate

**Session Service (Django App)**:
- Schedule management
- Conflict detection (Django signals)
- Capacity tracking
- Waitlist automation
- Models: Session, SessionRegistration, SpeakerAssignment
- Business logic in service layer (session_service.py)

**Registration Service (Django App)**:
- Ticket purchase flow
- Pricing rule engine (Django model methods)
- QR code generation (qrcode library)
- Payment webhook handling
- Models: Registration, TicketType, PricingRule
- Celery tasks for async processing

**Notification Service**:
- Email templates (django-templated-email)
- Push notification delivery (django-push-notifications)
- SMS sending (Twilio SDK)
- Queue processing (Celery + Redis)
- Tasks: send_email_task, send_push_notification_task

**Search Service**:
- Elasticsearch DSL queries (elasticsearch-dsl-py)
- Index management (django-elasticsearch-dsl)
- Autocomplete suggestions
- Django management commands for indexing

**Realtime Service**:
- Django Channels for WebSocket support
- Socket.io compatibility via socketio package
- Redis channel layer
- Consumers: EventConsumer, SessionConsumer
- Room-based broadcasting

**AI Orchestration Service (Django App)**:
- RAG query pipeline (LangChain + LangGraph)
- Recommendation batch jobs (Celery periodic tasks)
- Embedding generation (Google Generative AI)
- Views: ChatbotAPI, RecommendationAPI
- Integration with HuggingFace and Gemini APIs

### 3.3 Data Flow Between Components

#### User Registration Flow
```
1. User submits form → Next.js client
2. Client POST /api/v1/events/{id}/register (Django REST endpoint)
3. API Gateway validates JWT (djangorestframework-simplejwt)
4. Registration ViewSet:
   a. Validate ticket availability (model validation)
   b. Apply pricing rules (PricingRule model)
   c. Check for group discounts (custom logic)
5. Payment Service initiates Stripe checkout
6. Stripe webhook confirms payment (Django webhook view)
7. Registration Service:
   a. Create attendee record (PostgreSQL via Django ORM)
   b. Generate QR code (Celery task, store in R2)
   c. Trigger notification job (Celery beat)
8. Notification Service sends confirmation email (send_email_task)
9. Client receives success + redirects to ticket page
10. Background: Index attendee in Elasticsearch (post_save signal)
```

#### Real-Time Session Capacity Update
```
1. Attendee clicks "Register for Session"
2. Client sends WebSocket message via Django Channels
   {action: 'join_session', sessionId}
3. SessionConsumer:
   a. Validate capacity (check Redis counter)
   b. If space: increment counter, add user to set
   c. If full: add to waitlist
4. Broadcast to channel group (all clients in event room):
   {type: 'capacity_update', sessionId, available: N}
5. All clients update UI (green→yellow→red)
6. PostgreSQL updated async (Celery task - eventual consistency)
```

#### AI Chatbot Query Flow
```
1. User types question in chat widget
2. Client POST /api/v1/ai/chat (Django REST endpoint)
   {eventId, message, conversationId}
3. AI Service (Django view):
   a. Generate query embedding (GoogleGenerativeAIEmbeddings)
   b. Retrieve top 5 relevant docs from Faiss/ChromaDB
   c. Construct prompt with context (LangChain PromptTemplate)
   d. Send to HuggingFace Llama-4 endpoint
   e. Optional: Use LangGraph for complex multi-step workflows
4. Stream response back to client (Django StreamingHttpResponse)
5. Client renders markdown response
6. Log interaction (ClickHouse via clickhouse-driver)
```

### 3.4 Sync vs Async Operations

**Synchronous (Blocking)**:
- Authentication/authorization (Django middleware)
- Session registration (immediate feedback needed)
- QR code validation at check-in
- Real-time polling results
- Search queries (Elasticsearch)

**Asynchronous (Non-Blocking via Celery)**:
- Email sending (send_email_task)
- PDF badge generation (generate_badges_task)
- Analytics aggregation (aggregate_stats_task)
- Search index updates (update_search_index_task)
- AI recommendation computation (compute_recommendations_task - daily cron)
- Export generation (generate_csv_export_task)

**Event-Driven (Django Signals + Celery)**:
- Payment confirmation → trigger multiple workflows (post_save signal)
- Session update → broadcast to all attendees (post_save + Channels)
- Capacity threshold → notify organizer (custom signal)
- User profile change → recompute recommendations (post_save)

---

## 4. Technology Stack

### 4.1 Frontend

**Framework**: Next.js 14 (App Router)
- **Rationale**: Server Components for performance, built-in API routes, excellent SEO, hybrid rendering
- **Rendering**: Hybrid (SSR for landing, CSR for dashboards, ISR for event pages)

**UI Library**: React 18
- **State**: Zustand (global), React Query (server), useState (local)
- **Styling**: Tailwind CSS + shadcn/ui components
- **Forms**: React Hook Form + Zod validation
- **Charts**: Recharts
- **Calendar**: FullCalendar
- **Maps**: Konva.js (floor plan canvas)

**PWA**:
- Workbox (service worker generation)
- next-pwa plugin
- IndexedDB (Dexie.js wrapper)

**AI/ML (Client-Side)**:
- TensorFlow.js (gesture recognition)
- MediaPipe Hands
- Web Speech API (voice)
- Tesseract.js (OCR)

### 4.2 Backend

**Runtime**: Python 3.11+
**Framework**: Django 5.0 + Django REST Framework 3.14+
- **API Style**: RESTful (Django REST Framework)
- **WebSocket**: Django Channels 4.x + Socket.io compatibility layer
- **Validation**: Django REST Framework serializers + django-rest-framework validators
- **ORM**: Django ORM (migrations via Django's built-in system)

**Architecture Pattern**: Microservices
- Multiple Django applications/services
- Each service can be independently deployed
- Shared database with schema namespacing OR separate databases per service
- Inter-service communication via REST APIs or message queues

**Background Jobs**:
- Celery 5.x (Redis broker)
- Celery Beat (periodic tasks)
- Flower (monitoring)

**Key Django Packages**:
- `djangorestframework` - REST API framework
- `djangorestframework-simplejwt` - JWT authentication
- `django-channels` - WebSocket support
- `channels-redis` - Redis channel layer
- `celery` - Async task queue
- `django-celery-beat` - Periodic tasks
- `django-cors-headers` - CORS handling
- `django-filter` - API filtering
- `django-elasticsearch-dsl` - Elasticsearch integration
- `django-storages` - Cloud storage backends (S3/R2)
- `stripe` - Payment processing
- `qrcode` - QR code generation
- `Pillow` - Image processing
- `pandas` - Data manipulation (exports)
- `gunicorn` - WSGI server
- `daphne` - ASGI server (for Channels)

### 4.3 Database(s)

**Primary Database**: PostgreSQL 15
- **Schema**: Normalized (3NF) with strategic denormalization
- **Features**: JSONB for flexible fields, full-text search, Row-Level Security
- **Django Integration**: psycopg2-binary driver
- **Backups**: Automated daily snapshots

**Cache Layer**: Redis 7 (Upstash)
- Session storage (Django sessions)
- Rate limiting counters (django-ratelimit)
- Real-time capacity tracking
- Celery message broker
- Channels layer backend

**Search Engine**: Elasticsearch 8.x (Elastic Cloud)
- Full-text search
- Fuzzy matching
- Aggregations for facets
- Logging (ELK stack)
- Django integration via django-elasticsearch-dsl

**Analytics Database**: ClickHouse (ClickHouse Cloud)
- Event logging (click tracking, page views)
- Time-series metrics
- Fast aggregations for dashboards
- Python client: clickhouse-driver

**Vector Database**: Faiss (Facebook AI Similarity Search) or ChromaDB
- Embeddings for RAG
- Semantic search
- Low latency retrieval
- In-memory or persistent storage
- LangChain integration

**Object Storage**: Cloudflare R2
- Images (avatars, logos)
- Floor plan SVGs
- Generated PDFs (badges, tickets)
- Django-storages backend
- Cost-effective (no egress fees)

### 4.4 AI/ML Components

**LLM Provider**: HuggingFace
- Model: meta-llama/Llama-4-Maverick-17B-128E-Instruct
- Task: Conversational
- Integration: HuggingFaceEndpoint via LangChain
- Rate limits: Managed via HuggingFace Inference API tiers

**Embeddings Provider**: Google Generative AI (Gemini)
- Model: models/text-embedding-004
- Integration: GoogleGenerativeAIEmbeddings via LangChain
- High-quality semantic embeddings for RAG

**RAG Pipeline**:
- **Framework**: LangChain (Python)
- **Orchestration**: LangGraph (for complex multi-step reasoning if needed)
- **Vector Store**: Faiss (local/in-memory) or ChromaDB (persistent)
- **Text Splitting**: RecursiveCharacterTextSplitter
- **Chain**: RetrievalQA or ConversationalRetrievalChain

**Recommendation Engine**:
- Hybrid approach (collaborative + content-based)
- TensorFlow (Python) for server-side model training
- Scikit-learn for traditional ML algorithms
- Batch jobs (Celery periodic tasks) for nightly recomputation
- Model serialization with pickle or joblib

**Computer Vision (Client-Side)**:
- MediaPipe (Google) for gesture recognition
- TensorFlow.js for model inference
- Client-side only (privacy)

**Python AI/ML Libraries**:
- `langchain` - LLM orchestration framework
- `langgraph` - Complex reasoning workflows
- `google-generativeai` - Gemini embeddings
- `huggingface_hub` - HuggingFace model access
- `faiss-cpu` or `chromadb` - Vector storage
- `tensorflow` - Deep learning framework
- `scikit-learn` - Traditional ML algorithms
- `numpy` - Numerical computing
- `pandas` - Data manipulation

### 4.5 Cloud & Infrastructure

**Hosting**: 
- **Frontend**: Vercel (Next.js app)
  - Edge functions
  - Global CDN
  - Auto-scaling
  - Preview deployments per PR
- **Backend**: 
  - AWS EC2 / DigitalOcean Droplets / Railway (Django services)
  - Or containerized deployment (Docker + Kubernetes)
  - Nginx reverse proxy
  - Gunicorn (WSGI) + Daphne (ASGI)

**Database Hosting**:
- PostgreSQL: AWS RDS, Supabase, or DigitalOcean Managed Database
- Redis: Upstash, AWS ElastiCache, or self-hosted
- Elasticsearch: Elastic Cloud
- ClickHouse: ClickHouse Cloud

**Storage**: Cloudflare R2
**CDN**: Cloudflare (R2 integration)

**CI/CD**: GitHub Actions
- Run tests (pytest, Django test suite)
- Linting (flake8, black, pylint)
- Automated deployment
- Database migrations (Django migrate)

**Monitoring**:
- Sentry (error tracking - Python SDK)
- Django Debug Toolbar (development)
- Prometheus + Grafana (metrics)
- Celery Flower (task monitoring)
- Vercel Analytics (frontend Web Vitals)
- PostHog (product analytics)

**DNS**: Cloudflare
**SSL**: Automatic (Let's Encrypt, Cloudflare, or provider-managed)

### 4.6 Third-Party APIs/Services

**Payment**: Stripe (Test Mode)
- Python SDK: `stripe`
- Checkout session API
- Webhooks for confirmations

**Email**: SendGrid
- Python SDK: `sendgrid`
- Django integration: `django-templated-email` or custom
- Transactional templates
- Webhook for delivery tracking

**SMS**: Twilio (optional)
- Python SDK: `twilio`
- Critical notifications only

**Maps**: Google Maps Platform (optional)
- Geocoding
- Directions API
- Python client: `googlemaps`

**Calendar**: iCalendar (.ics generation)
- Python library: `icalendar`
- No external API

**Authentication**: Django built-in + djangorestframework-simplejwt
- Email/password (Django User model)
- Google OAuth (django-allauth or custom)
- Magic links (custom implementation)

---

## 5. Data Design (High Level)

### 5.1 Core Entities (Django Models)

```python
# users/models.py
from django.contrib.auth.models import AbstractUser
from django.db import models
import uuid

class CustomUser(AbstractUser):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    avatar_url = models.URLField(blank=True, null=True)
    role = models.CharField(
        max_length=20,
        choices=[
            ('super_admin', 'Super Admin'),
            ('organizer', 'Organizer'),
            ('staff', 'Staff'),
            ('attendee', 'Attendee'),
        ],
        default='attendee'
    )
    tenant = models.ForeignKey('tenants.Tenant', on_delete=models.CASCADE, related_name='users')
    profile_data = models.JSONField(default=dict)  # interests, industry, company, goals
    created_at = models.DateTimeField(auto_now_add=True)

# tenants/models.py
class Tenant(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=255)
    slug = models.SlugField(unique=True)
    subscription_tier = models.CharField(
        max_length=20,
        choices=[('free', 'Free'), ('pro', 'Pro'), ('enterprise', 'Enterprise')],
        default='free'
    )
    settings = models.JSONField(default=dict)
    created_at = models.DateTimeField(auto_now_add=True)

# events/models.py
class Event(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    tenant = models.ForeignKey('tenants.Tenant', on_delete=models.CASCADE, related_name='events')
    name = models.CharField(max_length=255)
    slug = models.SlugField()
    description = models.TextField()
    start_date = models.DateTimeField()
    end_date = models.DateTimeField()
    timezone = models.CharField(max_length=50)
    venue_data = models.JSONField(default=dict)  # address, floor_plans
    capacity = models.IntegerField()
    status = models.CharField(
        max_length=20,
        choices=[
            ('draft', 'Draft'),
            ('published', 'Published'),
            ('live', 'Live'),
            ('completed', 'Completed'),
            ('cancelled', 'Cancelled'),
        ],
        default='draft'
    )
    pricing_config = models.JSONField(default=dict)  # tiers, rules
    settings = models.JSONField(default=dict)  # features enabled, branding
    created_by = models.ForeignKey('users.CustomUser', on_delete=models.SET_NULL, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = ['tenant', 'slug']

# sessions/models.py
class Session(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    event = models.ForeignKey('events.Event', on_delete=models.CASCADE, related_name='sessions')
    title = models.CharField(max_length=255)
    description = models.TextField()
    start_time = models.DateTimeField()
    end_time = models.DateTimeField()
    room = models.CharField(max_length=100)
    capacity = models.IntegerField()
    speakers = models.ManyToManyField('users.CustomUser', related_name='speaking_sessions')
    track = models.CharField(max_length=100)
    tags = models.JSONField(default=list)
    metadata = models.JSONField(default=dict)  # slides_url, recording_url
    created_at = models.DateTimeField(auto_now_add=True)

# registrations/models.py
class Registration(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    event = models.ForeignKey('events.Event', on_delete=models.CASCADE, related_name='registrations')
    user = models.ForeignKey('users.CustomUser', on_delete=models.SET_NULL, null=True, blank=True)
    ticket_type = models.CharField(max_length=100)
    price_paid = models.DecimalField(max_digits=10, decimal_places=2)
    payment_status = models.CharField(
        max_length=20,
        choices=[('pending', 'Pending'), ('paid', 'Paid'), ('refunded', 'Refunded')],
        default='pending'
    )
    payment_intent_id = models.CharField(max_length=255, blank=True)  # Stripe
    qr_code_url = models.URLField(blank=True)
    checked_in_at = models.DateTimeField(null=True, blank=True)
    status = models.CharField(
        max_length=20,
        choices=[('confirmed', 'Confirmed'), ('waitlisted', 'Waitlisted'), ('cancelled', 'Cancelled')],
        default='confirmed'
    )
    custom_fields = models.JSONField(default=dict)
    created_at = models.DateTimeField(auto_now_add=True)

class SessionRegistration(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    session = models.ForeignKey('sessions.Session', on_delete=models.CASCADE)
    user = models.ForeignKey('users.CustomUser', on_delete=models.CASCADE)
    registration = models.ForeignKey('Registration', on_delete=models.CASCADE)
    status = models.CharField(
        max_length=20,
        choices=[('registered', 'Registered'), ('waitlisted', 'Waitlisted'), ('attended', 'Attended')],
        default='registered'
    )
    registered_at = models.DateTimeField(auto_now_add=True)

# networking/models.py
class Connection(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    event = models.ForeignKey('events.Event', on_delete=models.CASCADE)
    user1 = models.ForeignKey('users.CustomUser', on_delete=models.CASCADE, related_name='connections_1')
    user2 = models.ForeignKey('users.CustomUser', on_delete=models.CASCADE, related_name='connections_2')
    match_score = models.IntegerField()  # 0-100
    status = models.CharField(
        max_length=20,
        choices=[('suggested', 'Suggested'), ('contacted', 'Contacted'), ('connected', 'Connected')],
        default='suggested'
    )
    created_at = models.DateTimeField(auto_now_add=True)

# engagement/models.py
class Poll(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    session = models.ForeignKey('sessions.Session', on_delete=models.CASCADE)
    question = models.TextField()
    options = models.JSONField(default=list)
    results = models.JSONField(default=dict)
    status = models.CharField(
        max_length=20,
        choices=[('draft', 'Draft'), ('active', 'Active'), ('closed', 'Closed')],
        default='draft'
    )
    created_at = models.DateTimeField(auto_now_add=True)

class Question(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    session = models.ForeignKey('sessions.Session', on_delete=models.CASCADE)
    user = models.ForeignKey('users.CustomUser', on_delete=models.CASCADE)
    text = models.TextField()
    upvotes = models.IntegerField(default=0)
    status = models.CharField(
        max_length=20,
        choices=[('pending', 'Pending'), ('approved', 'Approved'), ('answered', 'Answered')],
        default='pending'
    )
    created_at = models.DateTimeField(auto_now_add=True)

# notifications/models.py
class Notification(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey('users.CustomUser', on_delete=models.CASCADE)
    type = models.CharField(
        max_length=20,
        choices=[('email', 'Email'), ('push', 'Push'), ('sms', 'SMS')],
    )
    title = models.CharField(max_length=255)
    body = models.TextField()
    status = models.CharField(
        max_length=20,
        choices=[('pending', 'Pending'), ('sent', 'Sent'), ('failed', 'Failed')],
        default='pending'
    )
    sent_at = models.DateTimeField(null=True, blank=True)
    metadata = models.JSONField(default=dict)
    created_at = models.DateTimeField(auto_now_add=True)

# venue/models.py
class FloorPlanObject(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    event = models.ForeignKey('events.Event', on_delete=models.CASCADE)
    type = models.CharField(
        max_length=20,
        choices=[
            ('seat', 'Seat'),
            ('booth', 'Booth'),
            ('stage', 'Stage'),
            ('exit', 'Exit'),
            ('restroom', 'Restroom'),
        ]
    )
    position = models.JSONField(default=dict)  # x, y, rotation
    metadata = models.JSONField(default=dict)  # booth_company, capacity
    floor_level = models.IntegerField(default=1)
    created_at = models.DateTimeField(auto_now_add=True)

# ai/models.py
class ChatMessage(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey('users.CustomUser', on_delete=models.CASCADE)
    event = models.ForeignKey('events.Event', on_delete=models.CASCADE)
    conversation_id = models.UUIDField()
    role = models.CharField(
        max_length=20,
        choices=[('user', 'User'), ('assistant', 'Assistant')],
    )
    content = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
```

### 5.2 Relationships

```
One-to-Many:
- Tenant → Events
- Event → Sessions
- Event → Registrations
- Session → SessionRegistrations
- User → Registrations
- Session → Polls
- Session → Questions

Many-to-Many:
- Users ↔ Sessions (via SessionRegistration)
- Users ↔ Users (via Connection for networking)
- Sessions ↔ Users (speakers via ManyToManyField)

Self-Referential:
- User (organizer) → Events (created_by ForeignKey)
```

### 5.3 Read/Write Patterns

**High Read**:
- Event details (Django cache framework, Redis)
- Session list (queryset caching)
- Floor plan (static assets on CDN)
- Search results (Elasticsearch)

**High Write**:
- Session registrations (real-time capacity updates → Redis)
- Poll votes (Redis counters, async flush to PostgreSQL via Celery)
- Check-ins (Redis, batch write to PostgreSQL)

**Balanced**:
- User profiles
- Notifications (write-heavy during events, read-light)

**Read-Heavy Analytics**:
- Dashboard metrics (pre-aggregated in ClickHouse)
- Attendance reports (Django aggregation queries or materialized views)

### 5.4 Data Ownership

**Tenant Isolation**:
- All event-related tables include `event` ForeignKey (which links to tenant)
- Django model-level filtering in querysets
- Custom middleware to enforce tenant context
- Django REST Framework permissions for fine-grained access control

**User Data**:
- Users belong to tenants but can attend events across tenants
- Registration ties user to specific event
- Privacy: Users control networking visibility per event

**Shared Data**:
- System-wide: User accounts, authentication
- Tenant-specific: Events, sessions, registrations
- No cross-tenant data leakage (enforced via Django ORM filters)

---

## 6. Security & Privacy

### 6.1 Authentication & Authorization Model

**Authentication**:
- Django's built-in authentication system (AbstractUser)
- JWT strategy via djangorestframework-simplejwt
- Providers:
  - Email/password (Django User model with pbkdf2_sha256 hashing)
  - Google OAuth 2.0 (django-allauth or custom)
  - Magic links (custom implementation with time-limited tokens)
- Session management:
  - Access token (JWT, 15 min expiry)
  - Refresh token (HTTP-only cookie, 7 days)
  - Token rotation on refresh

**Authorization (RBAC)**:
```
Roles Hierarchy:
super_admin
  ├── Full system access
  └── Tenant management

organizer (tenant-scoped)
  ├── Create/edit events
  ├── View analytics
  ├── Manage staff
  └── Export data

staff (event-scoped)
  ├── Check-in attendees
  ├── View schedules
  └── Handle support

attendee (event-scoped)
  ├── Register for sessions
  ├── View agenda
  └── Network with others
```

**Permissions**:
- Stored in JWT claims
- Validated via Django REST Framework permission classes
- Custom permission classes for resource-level checks
- Django's built-in groups and permissions system

### 6.2 Data Protection

**Encryption**:
- At Rest: PostgreSQL encryption (provider-dependent)
- In Transit: TLS 1.3 (HTTPS everywhere, enforced via settings.SECURE_SSL_REDIRECT)
- Sensitive Fields: Django's field-level encryption (django-encrypted-model-fields)

**PII Handling**:
- Minimal collection (only what's needed)
- GDPR compliance:
  - Right to access (custom Django management command or API endpoint)
  - Right to deletion (soft delete + anonymization via model methods)
  - Data retention policy (Celery periodic task for cleanup)
- Email/phone hashing for deduplication (Python hashlib)

**Payment Security**:
- PCI compliance via Stripe (no card data stored)
- Stripe webhooks verified via signature (Stripe Python SDK)
- Payment intents for SCA (Strong Customer Authentication)

### 6.3 API Security

**Rate Limiting**:
- django-ratelimit with Redis backend
- Tiers:
  - Anonymous: 100 req/hour
  - Authenticated: 1000 req/hour
  - Admin: 5000 req/hour
- Custom rate limit classes for Django REST Framework

**Input Validation**:
- Django REST Framework serializers with field validators
- SQL injection prevention (Django ORM parameterized queries)
- XSS prevention (Django template escaping + CSP headers)
- CSRF protection (Django middleware for state-changing operations)

**CORS**:
- django-cors-headers
- Whitelist origins in settings.py
- Credentials allowed only for authenticated requests

**Content Security Policy (CSP)**:
```python
# settings.py
CSP_DEFAULT_SRC = ("'self'",)
CSP_SCRIPT_SRC = ("'self'", "'unsafe-eval'", "https://cdn.vercel.com")
CSP_STYLE_SRC = ("'self'", "'unsafe-inline'")
CSP_IMG_SRC = ("'self'", "https://cloudflare.com", "data:", "blob:")
CSP_CONNECT_SRC = ("'self'", "https://api.stripe.com", "wss://your-domain.com")
```

### 6.4 Rate Limiting & Abuse Prevention

**API Endpoints**:
- Login: 5 attempts/15 min per IP (django-ratelimit)
- Registration: 10/hour per IP
- Search: 60/min per user
- AI Chatbot: 20/hour per user (cost control)

**WebSocket**:
- Connection limit: 100 per user (Django Channels middleware)
- Message rate: 10/second per connection (custom throttling)
- Auto-disconnect idle clients (5 min timeout)

**Payment**:
- Fraud detection via Stripe Radar
- Velocity checks (max 3 registrations/5 min per card - custom logic)

**DDoS Protection**:
- Cloudflare WAF (if using Cloudflare)
- Nginx rate limiting
- Django middleware for additional protection

---

## 7. Scalability & Performance

### 7.1 Expected Load Assumptions

**Hackathon Demo**:
- 3 concurrent events
- 500 attendees per event
- 50 sessions per event
- 10 concurrent organizers

**Production (6 months)**:
- 100 concurrent events
- 50,000 total attendees
- 5,000 sessions
- 1,000 organizers

**Peak Load**:
- 500 req/sec (API)
- 10,000 concurrent WebSocket connections
- 50 GB data in PostgreSQL
- 1M documents in Elasticsearch

### 7.2 Scaling Strategy

**Frontend (Next.js on Vercel)**:
- Auto-scaling (serverless functions)
- Edge caching (Vercel Edge Network)
- Image optimization (Next.js Image component → WebP)
- Code splitting (route-based)

**Backend (Django)**:
- Horizontal scaling (multiple Gunicorn/Daphne workers)
- Load balancing (Nginx or cloud load balancer)
- Connection pooling (PgBouncer for PostgreSQL)
- Celery workers can scale independently
- Redis Sentinel for high availability

**Database**:
- PostgreSQL: Vertical scaling initially, then read replicas
- Django database router for read/write splitting
- Redis: Cluster mode (Upstash auto-scales)

**Real-Time**:
- Django Channels with Redis channel layer (horizontal scaling)
- Multiple Daphne instances behind load balancer
- Sticky sessions if needed

**AI/ML**:
- HuggingFace API (managed scaling)
- Gemini API (managed scaling)
- Client-side models (offload to user devices)
- Batch processing for recommendations (Celery periodic tasks)

**Storage**:
- CDN for static assets (Cloudflare)
- R2 auto-scales (no capacity planning)
- Django staticfiles served via CDN in production

### 7.3 Bottlenecks & Mitigation

**Bottleneck 1: Database Write Contention (Session Registration)**
- Mitigation: Redis counters → eventual consistency to PostgreSQL (Celery tasks)
- Technique: Django select_for_update() for critical sections

**Bottleneck 2: Real-Time Broadcasting (10K concurrent users)**
- Mitigation: Room-based subscriptions via Django Channels groups
- Technique: Horizontal scaling with Redis channel layer

**Bottleneck 3: Search Query Latency**
- Mitigation: Elasticsearch with replicas
- Caching: Django cache framework for popular queries (5 min TTL)

**Bottleneck 4: AI Chatbot Cost & Latency**
- Mitigation: Rate limiting (20 queries/hour/user via django-ratelimit)
- Caching: Identical questions cached (semantic similarity check in Python)
- Streaming: Django StreamingHttpResponse for progressive response

**Bottleneck 5: Badge PDF Generation**
- Mitigation: Queue-based processing (Celery)
- Pre-generation: Generate on registration, not on-demand (Celery task)

### 7.4 Performance Targets

**Web Vitals (Lighthouse)**:
- Performance: >85
- Accessibility: >90
- Best Practices: >95
- SEO: >90

**API Response Times**:
- p50: <100ms
- p95: <500ms
- p99: <1s
- Django Debug Toolbar for profiling

**WebSocket Latency**:
- Message delivery: <200ms
- Broadcast fanout (1000 users): <1s

**PWA**:
- Time to Interactive (TTI): <3s
- First Contentful Paint (FCP): <1.5s
- Offline ready: 100% core features

---

## 8. Failure Handling

### 8.1 Error Handling Philosophy

**Fail Fast, Recover Gracefully**:
- Validate early (DRF serializers + custom validators)
- Descriptive error messages (DRF exception handler)
- Structured error responses (custom exception handler for RFC 7807 format)

**User Experience**:
- Never show stack traces to users (DEBUG=False in production)
- Friendly error messages with actionable guidance
- Automatic retry for transient failures (network)

**Developer Experience**:
- Detailed error logs (Sentry Python SDK)
- Django logging framework
- Error tracking dashboards
- Alert on critical errors (Sentry integrations)

### 8.2 Retry Strategies

**API Requests (Client-Side)**:
- Exponential backoff (2^n seconds, max 32s)
- Max retries: 3
- Idempotency keys for mutations (custom header validation)

**Background Jobs (Celery)**:
- Automatic retry (max_retries=5)
- Exponential backoff (via autoretry_for)
- Dead letter queue (Celery result backend)

**WebSocket Reconnection**:
- Auto-reconnect on disconnect (client-side)
- Exponential backoff (1s, 2s, 4s, 8s, max 30s)
- Django Channels handles connection state

**Payment Webhooks**:
- Stripe retries automatically (3 days)
- Manual replay via Django admin action

### 8.3 Graceful Degradation

**Offline Mode (PWA)**:
- Core features work: agenda viewing, QR display, saved contacts
- Queue mutations: check-ins, notes (sync when online via service worker)
- UI indicator: "You're offline. Changes will sync later."

**AI Service Failure**:
- Chatbot: Fallback to canned responses (try/except in Django view)
- Recommendations: Show popular sessions instead of personalized (default queryset)

**Search Service Down**:
- Fallback: PostgreSQL full-text search (Django ORM __search)
- Autocomplete disabled, basic search available

**Payment Failure**:
- Retry with different payment method
- Manual invoice option (email organizer)
- Graceful error: "Payment failed. Please try again or contact support."

**Real-Time Service Down**:
- Fallback: Polling (client-side, every 5s for capacity updates)
- UI degrades to static page (no live updates)

### 8.4 Circuit Breakers

**External APIs** (HuggingFace, Gemini, Stripe, SendGrid):
- Custom circuit breaker decorator for Django views/tasks
- Circuit opens after 5 consecutive failures
- Half-open state after 60s cooldown
- Fallback behavior activated

**Database**:
- Connection pool exhaustion → Django middleware returns 503
- Read replica failure → route to primary (Django database router)

---

## 9. Constraints & Assumptions

### 9.1 Hackathon Constraints

**Time Limit**: 48-72 hours (assuming standard hackathon duration)
- **Implication**: Prioritize P0 features, use managed services, minimal custom infra

**Team Size**: 2-4 developers (assumed)
- **Implication**: Clear task breakdown, leverage Django's batteries-included philosophy

**Budget**: $0-$200 (free tier usage)
- **Implication**: PostgreSQL free tier, Redis free tier, Stripe test mode, HuggingFace/Gemini free tier

**Judging Criteria** (assumed):
- Innovation (AI features score big)
- Technical complexity (real-time, PWA, accessibility)
- Completeness (end-to-end flows working)
- Presentation (live demo, video)

### 9.2 Time Assumptions

**Development Phases**:
1. **Setup (8 hours)**: Django project setup, apps structure, models, migrations
2. **Core Features (20 hours)**: Registration, sessions, floor plan, REST APIs
3. **AI Features (12 hours)**: Chatbot (LangChain+Gemini+Llama), recommendations (TensorFlow), networking
4. **Accessibility (8 hours)**: Voice, gestures, screen reader
5. **Polish (8 hours)**: UI/UX, testing (pytest), deployment
6. **Documentation (4 hours)**: README, API docs (drf-spectacular), video, presentation

**Critical Path**:
- Day 1: Foundation (Django setup, models, auth) + core event management
- Day 2: AI features (RAG pipeline, recommendations) + real-time (Channels)
- Day 3: Accessibility + final polish + deployment

### 9.3 Cost Assumptions

**Infrastructure (Monthly, Scaled for Demo)**:
- Vercel Hobby: $0 (frontend)
- Django Hosting: $0-$10 (DigitalOcean droplet or Railway free tier)
- PostgreSQL: $0 (managed DB free tier)
- Upstash Redis: $0 (free tier: 10K commands/day)
- Elasticsearch: $0 (use Elastic free tier 14-day trial)
- Cloudflare R2: ~$0 (10GB free storage)
- HuggingFace API: ~$0-$10 (free tier + inference API)
- Gemini API: ~$0-$10 (free tier embeddings)
- Stripe: $0 (test mode)
- SendGrid: $0 (100 emails/day free)

**Total Estimated Cost**: ~$20-$50 for hackathon demo

**Production Scale** (estimated):
- $300-700/month for 10K MAU
- $2000-4000/month for 100K MAU

### 9.4 Resource Assumptions

**Team Skills**:
- Frontend: React, Next.js, Tailwind
- Backend: Python, Django, Django REST Framework, PostgreSQL
- AI: Basic LLM API usage, LangChain, vector embeddings
- DevOps: Git, Docker (optional), deployment

**Learning Curve**:
- Django basics: 4-6 hours (if new to Django)
- Django Channels: 3-4 hours
- LangChain + RAG: 4-6 hours
- TensorFlow.js/MediaPipe: 4-6 hours
- PWA setup: 2 hours

### 9.5 Technical Assumptions

**Browser Support**:
- Chrome 100+ (primary target)
- Safari 15+ (iOS PWA)
- Firefox 100+ (best-effort)
- Edge 100+ (Chromium-based)

**Network**:
- Minimum: 3G connection for initial load
- Offline: Core features work without network
- Bandwidth: Optimized for <5MB initial load

**Data Volume** (per event):
- Attendees: 100-5000
- Sessions: 10-200
- Messages (chatbot): 500-5000
- Polls/Q&A: 50-500

**Concurrency**:
- Peak: 100-1000 simultaneous users per event
- Real-time: 50-500 concurrent WebSocket connections per event

### 9.6 Legal & Compliance Assumptions

**GDPR Compliance**:
- User consent for data collection (Django forms)
- Right to erasure implemented (Django management command)
- Data portability (Django export functionality)
- Privacy policy & terms of service

**Accessibility**:
- WCAG 2.2 Level AA target
- Mandatory for public events in many jurisdictions

**Payment Compliance**:
- PCI-DSS via Stripe (offload responsibility)
- No card data stored in Django

**Content Moderation**:
- User-generated content (Q&A, polls): Django admin moderation tools
- Profanity filter (basic, optional - Python library)

---

## 10. Open Questions & Decisions Needed

### 10.1 Technical Decisions

1. **GraphQL vs REST**: Use GraphQL for complex nested queries (dashboard) or stick to REST?
   - **Decision**: REST API via Django REST Framework
   - **Rationale**: Faster development, simpler for hackathon, DRF provides excellent tooling

2. **Monolith vs Microservices**: Deploy as single app or split services?
   - **Decision**: Microservices architecture
   - **Rationale**: Better scalability, independent deployment, team specialization
   - **Implementation**: Separate Django apps that can be deployed independently, communicate via REST APIs or message queues

3. **Real-Time Library**: Socket.io vs native WebSockets vs Django Channels?
   - **Decision**: Django Channels with Socket.io compatibility
   - **Rationale**: Native Django integration, mature ecosystem, supports both WebSockets and fallback mechanisms

4. **AI Model Hosting**: Self-host vs API?
   - **Decision**: HuggingFace API for LLM (Llama-4), Gemini API for embeddings
   - **Rationale**: Faster development, no infrastructure overhead, cost-effective for hackathon scale
   - **Implementation**: LangChain orchestration layer, Faiss/ChromaDB for vector storage

5. **Gesture Control Scope**: Full navigation or limited to specific features?
   - **Recommendation**: Limited to floor plan zoom/navigation (high wow factor, manageable scope)
   - **Implementation**: TensorFlow.js + MediaPipe Hands on client side

### 10.2 Product Decisions

1. **Free Tier**: How much functionality to give away?
   - **Proposal**: 1 active event, 100 attendees, basic features

2. **Pricing Model**: Per event or subscription?
   - **Proposal**: Per-event pricing (easier for organizers)

3. **Multi-Language**: Launch with one language or multiple?
   - **Proposal**: English only for MVP (django-modeltranslation for future i18n)

4. **Mobile Apps**: PWA only or native later?
   - **Proposal**: PWA for hackathon, native in Phase 2

### 10.3 Business Decisions

1. **Target Market**: B2B (corporate events) or B2C (community events)?
   - **Proposal**: B2B initially (higher willingness to pay)

2. **Go-to-Market**: Self-service or sales-led?
   - **Proposal**: Self-service signup, sales for enterprise

3. **Differentiation**: What's the moat?
   - **Answer**: AI-powered personalization (LangChain + Gemini + Llama-4) + accessibility + offline-first + microservices scalability

---

## Appendix

### A. Glossary

- **RAG**: Retrieval-Augmented Generation (LLM + vector search)
- **PWA**: Progressive Web App
- **WCAG**: Web Content Accessibility Guidelines
- **RLS**: Row-Level Security
- **TTI**: Time to Interactive
- **FCP**: First Contentful Paint
- **RBAC**: Role-Based Access Control
- **SCA**: Strong Customer Authentication (EU payment regulation)
- **DRF**: Django REST Framework
- **ORM**: Object-Relational Mapping

### B. References

- Django Documentation: https://docs.djangoproject.com/
- Django REST Framework: https://www.django-rest-framework.org/
- Django Channels: https://channels.readthedocs.io/
- LangChain Documentation: https://python.langchain.com/
- HuggingFace Documentation: https://huggingface.co/docs
- Google Generative AI: https://ai.google.dev/
- Stripe API: https://stripe.com/docs/api
- MediaPipe: https://google.github.io/mediapipe/
- WCAG 2.2: https://www.w3.org/TR/WCAG22/
- TensorFlow: https://www.tensorflow.org/
- Faiss: https://github.com/facebookresearch/faiss
- ChromaDB: https://www.trychroma.com/

### C. Revision History

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 1.0 | 2026-02-10 | Principal Architect | Initial HLD for hackathon |
| 2.0 | 2026-02-10 | Principal Architect | Updated with Django backend, TensorFlow, LangChain (Gemini + Llama-4), Microservices architecture |

---

**Document Status**: ✅ Ready for Development

