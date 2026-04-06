"""
Chapter definitions — structured dicts that drive both claude_writer.py (content generation)
and generator.py (PDF layout).
Each chapter has a title, intro, and a list of sections with prompts for Claude.
"""

PERSONA = (
    "You are Frank Gerv, founder of Nova Dev Automation, writing a practical, "
    "no-fluff guide for entrepreneurs and side-hustlers who want to make real money "
    "with Claude AI. Be specific: include dollar figures, time estimates, real platform names, "
    "and concrete action steps. Write in first person where appropriate. "
    "Target reader: non-technical business owner or freelancer aged 25-55. "
    "Tone: direct, confident, encouraging. Never use generic AI hype."
)

CHAPTERS = [
    {
        "number": 1,
        "title": "The Claude AI Opportunity",
        "intro": "Why right now is the best time to monetize Claude AI — and why most people are still sleeping on it.",
        "sections": [
            {
                "heading": "Why Claude AI Is Different From ChatGPT for Business",
                "prompt": (
                    "Write 400 words explaining why Claude AI (by Anthropic) is uniquely suited for "
                    "business monetization vs ChatGPT. Cover: longer context window (200k tokens), "
                    "better instruction-following, API pricing ($3/M input tokens for Sonnet), "
                    "and the Claude Code agent capability. Be specific with current pricing and capabilities."
                ),
            },
            {
                "heading": "The Six Income Streams We'll Cover",
                "prompt": (
                    "Write 300 words introducing the 6 income streams covered in this guide: "
                    "1) Freelancing, 2) SaaS products, 3) Prompt packs, 4) AI automation services, "
                    "5) Content at scale, 6) Agency/reselling. Give a one-sentence income potential "
                    "estimate for each ($500/mo, $2k/mo, etc.). End with why any one of these alone "
                    "can replace a full-time income."
                ),
            },
            {
                "heading": "What You Need to Get Started (The Real List)",
                "prompt": (
                    "Write 250 words on the actual minimum requirements: Anthropic account (free tier), "
                    "Python basics OR no-code tools (n8n, Dify), a laptop, and 5-10 hours/week. "
                    "Debunk the myth that you need to be a developer. Mention that this guide includes "
                    "no-code paths for every income stream."
                ),
            },
        ],
    },
    {
        "number": 2,
        "title": "Freelancing With Claude AI",
        "intro": "How to land your first $500-$2,000 client using Claude AI as your secret weapon — this week.",
        "sections": [
            {
                "heading": "The Highest-Paying Freelance Services You Can Offer",
                "prompt": (
                    "Write 400 words listing the top 5 freelance services where Claude AI gives you "
                    "a massive edge: copywriting, code review/documentation, research reports, "
                    "proposal writing, and customer support script creation. For each: typical rate "
                    "($/hour or $/project), platforms to find clients (Upwork, Fiverr, LinkedIn), "
                    "and how Claude specifically helps you deliver 3-5x faster."
                ),
            },
            {
                "heading": "Your Upwork & Fiverr Profile Setup",
                "prompt": (
                    "Write 350 words on exactly how to set up a Upwork or Fiverr profile that positions "
                    "you as an AI-powered specialist. Include: headline formulas, gig title examples, "
                    "how to write your description with Claude, pricing tiers ($50/$150/$300), "
                    "and the one portfolio piece that wins most clients (a before/after example)."
                ),
            },
            {
                "heading": "Delivering at 5x Speed: My Claude Workflow",
                "prompt": (
                    "Write 350 words describing a real Claude-powered freelance workflow: "
                    "client brief → Claude draft → human edit → delivery. Include a sample system "
                    "prompt for a copywriting gig. Show how what takes a normal freelancer 4 hours "
                    "takes 45 minutes with Claude, and what that means for monthly income if you "
                    "handle 4x more clients."
                ),
            },
        ],
    },
    {
        "number": 3,
        "title": "Building a SaaS Product With Claude",
        "intro": "How to wrap Claude's API into a niche product that charges $20-$97/month — without being a developer.",
        "sections": [
            {
                "heading": "The Niche SaaS Formula: Small Audience, Big Problem",
                "prompt": (
                    "Write 400 words on how to find a profitable niche for a Claude-powered SaaS. "
                    "Framework: pick an industry (real estate, law, e-commerce, fitness), identify "
                    "one repetitive content/data task they hate, wrap Claude API in a simple UI. "
                    "Give 3 real niche examples with estimated MRR potential and example pricing pages."
                ),
            },
            {
                "heading": "No-Code SaaS: Building With Dify or Bubble",
                "prompt": (
                    "Write 400 words explaining how to build a Claude-powered SaaS without coding "
                    "using Dify.ai (self-hostable, free) or Bubble.io. Step-by-step: "
                    "connect Claude API key → build prompt template → create form UI → "
                    "add Stripe payment → launch. Include realistic time estimate (1-2 weekends)."
                ),
            },
            {
                "heading": "Pricing, Trials, and Getting to $1k MRR",
                "prompt": (
                    "Write 350 words on SaaS pricing strategy for a Claude-powered tool: "
                    "freemium vs free trial, $19/$49/$97 tiers, usage limits that encourage upgrades. "
                    "Include math: 21 customers at $49/mo = $1,029 MRR. Where to post for early users: "
                    "Product Hunt, Reddit, Indie Hackers, niche Facebook groups."
                ),
            },
        ],
    },
    {
        "number": 4,
        "title": "Selling Prompt Packs as Digital Products",
        "intro": "The simplest business model in this guide: create once, sell forever on autopilot.",
        "sections": [
            {
                "heading": "What Prompt Packs Are and Why People Pay $27-$97 For Them",
                "prompt": (
                    "Write 350 words explaining the prompt pack business model: curated, tested Claude "
                    "prompts for a specific use case (marketing, legal, e-commerce). Why buyers pay: "
                    "saves research time, guaranteed to work, specific to their industry. "
                    "Include 3 real Gumroad examples with their actual prices and sales estimates."
                ),
            },
            {
                "heading": "Creating a $47 Prompt Pack This Weekend",
                "prompt": (
                    "Write 400 words with a step-by-step process: pick niche → generate 30 prompts "
                    "with Claude → test each → write usage examples → package as PDF or Notion doc → "
                    "list on Gumroad. Include a sample table of contents for a 'Real Estate Agent' "
                    "prompt pack and how to use Claude to write the sales copy."
                ),
            },
            {
                "heading": "Driving Traffic to Your Prompt Pack",
                "prompt": (
                    "Write 300 words on zero-budget marketing for prompt packs: "
                    "post sample prompts on Reddit (r/ChatGPT, niche subreddits), "
                    "Twitter/X threads, LinkedIn posts, and Facebook groups. "
                    "Include a 5-tweet thread structure that drives Gumroad sales. "
                    "Realistic expectation: 2-5 sales/day at $47 = $2,820-$7,050/month."
                ),
            },
        ],
    },
    {
        "number": 5,
        "title": "Selling AI Automation Services — The Nova Dev Model",
        "intro": "This is my actual business. Here's exactly how I built Nova Dev Automation from $0 to recurring revenue, targeting local small businesses.",
        "sections": [
            {
                "heading": "Why Small Businesses Are the Perfect Client",
                "prompt": (
                    "Write 400 words (written as Frank Gerv) explaining why local small businesses — "
                    "veterinary clinics, plumbers, electricians, restaurants — are the best clients "
                    "for AI automation services. Key points: they don't know AI exists for them, "
                    "they have obvious pain points (missed calls, repetitive emails, no-shows), "
                    "they pay $500-$2,000/mo for real solutions, and they renew because the ROI is obvious. "
                    "Include a real example of a problem → Claude solution → monthly value."
                ),
            },
            {
                "heading": "My 3-Step Sales Process (No Cold Calling Required)",
                "prompt": (
                    "Write 400 words (as Frank Gerv) describing the exact outreach process for Nova Dev: "
                    "1) Find businesses on Google Maps with weak online presence, "
                    "2) Send a personalized 5-sentence email about one specific problem you noticed, "
                    "3) Offer a free 15-minute audit call. Include the exact email template used, "
                    "expected open rate (40-60% for personalized), and conversion rate to paid client "
                    "(1 in 5 calls = client at $750/mo average). Math: 20 emails → 4 calls → 1 client."
                ),
            },
            {
                "heading": "What to Deliver: The $750/Month AI Automation Package",
                "prompt": (
                    "Write 400 words describing what to include in a $500-$1,000/month retainer: "
                    "AI chatbot for their website (built with Dify + Claude), automated follow-up email "
                    "sequences, monthly performance report. Tools needed: Claude API ($20-50/mo), "
                    "Dify.ai (self-hosted, free), n8n for automation ($20/mo). "
                    "Total cost: ~$70/mo, revenue: $750/mo. Margin: 90%. "
                    "Scale math: 10 clients = $7,500 MRR at 90% margin."
                ),
            },
            {
                "heading": "How I Use Claude to Deliver the Work",
                "prompt": (
                    "Write 350 words (as Frank Gerv) on the actual Claude workflow for delivering "
                    "client work: writing chatbot system prompts tailored to the business, "
                    "drafting email sequences, generating monthly reports, and building the FAQ base. "
                    "Include a sample system prompt for a veterinary clinic chatbot. "
                    "Emphasize that Claude does 80% of the work — you do the setup, the client pays monthly."
                ),
            },
        ],
    },
    {
        "number": 6,
        "title": "Content Creation at Scale",
        "intro": "How to build a $3,000-$10,000/month content business using Claude as your writing engine.",
        "sections": [
            {
                "heading": "Ghost-Writing: Sell Your Claude Output as Your Own Service",
                "prompt": (
                    "Write 350 words on ghost-writing with Claude for business owners and executives. "
                    "Services: LinkedIn posts ($500-$2k/mo retainer), newsletters ($500-$1k/mo), "
                    "blog posts ($200-$500 each). How to find clients: LinkedIn DMs to founders, "
                    "Upwork 'ghostwriter' search, content agency partnerships. "
                    "Claude workflow: client fills a 10-question brief → Claude drafts → you edit → deliver. "
                    "Show 5-client math: $1,000 × 5 = $5,000/month working 15 hours/week."
                ),
            },
            {
                "heading": "Building a Newsletter Empire",
                "prompt": (
                    "Write 350 words on creating a monetized niche newsletter powered by Claude: "
                    "pick a niche (AI tools for dentists, e-commerce ops, real estate investing), "
                    "publish 2x/week, grow to 1,000 subscribers, monetize via sponsorships ($500-$1,500 "
                    "per issue at 5k subs) and premium tiers ($9-$19/mo). "
                    "Claude workflow for each issue: research brief → Claude draft → human curation → schedule. "
                    "Include Beehiiv as the recommended platform."
                ),
            },
            {
                "heading": "YouTube & Podcast Scripts at 10x Speed",
                "prompt": (
                    "Write 300 words on using Claude to script YouTube videos or podcast episodes for "
                    "clients. Rates: $150-$500 per script, 3-5 scripts/week = $2,250-$10,000/month. "
                    "How to pitch: find YouTubers with 5k-100k subs who post inconsistently and "
                    "offer to take scripting off their plate. Include a sample Claude prompt for "
                    "a 10-minute YouTube script outline."
                ),
            },
        ],
    },
    {
        "number": 7,
        "title": "The Agency & Reselling Model",
        "intro": "Build a team of AI tools that work 24/7 and charge clients like you have 10 employees.",
        "sections": [
            {
                "heading": "White-Labeling Claude-Powered Tools",
                "prompt": (
                    "Write 350 words on white-labeling: take open-source Claude-powered tools "
                    "(Dify, n8n, open-source chatbots), brand them as your own service, charge $500-$2k/mo. "
                    "Client sees 'Powered by YourBrand AI' not 'Powered by Claude'. "
                    "Three white-label business ideas with setup costs and monthly revenue potential. "
                    "Legal note: always comply with Anthropic's usage policies."
                ),
            },
            {
                "heading": "Subcontracting: Sell, Then Build (Or Buy)",
                "prompt": (
                    "Write 300 words on the subcontracting model: sell AI automation to a client at "
                    "$1,500/mo, subcontract delivery to a freelancer for $400/mo, keep $1,100. "
                    "Where to find AI freelancers: Upwork, AI-talent Discord servers. "
                    "How to vet them: test project, portfolio review. "
                    "Scale: manage 10 clients, subcontract 8, personally handle 2 = $11,000 MRR."
                ),
            },
            {
                "heading": "Productized Service: The $997 One-Time Setup",
                "prompt": (
                    "Write 350 words on a productized AI setup service: charge $997 to build and "
                    "deploy a Claude-powered chatbot for a business in 5 days. Fixed scope, "
                    "fixed price, repeatable delivery. Claude does 90% of the setup work. "
                    "Target: 4 setups/month = $3,988 + upsell to $497/mo maintenance retainer. "
                    "Include a simple scope-of-work template for client proposals."
                ),
            },
        ],
    },
    {
        "number": 8,
        "title": "Your 30-Day Action Plan",
        "intro": "Stop reading and start earning. Here is your exact roadmap for the next 30 days.",
        "sections": [
            {
                "heading": "Days 1-7: Foundation",
                "prompt": (
                    "Write 350 words with a day-by-day action plan for the first week: "
                    "Day 1: Create Anthropic account + read API docs (2 hrs). "
                    "Day 2: Pick your ONE income stream from this guide. "
                    "Day 3-4: Set up profiles/tools (Gumroad, Upwork, or Dify depending on stream). "
                    "Day 5: Create your first Claude-powered output (sample gig deliverable, prompt pack draft, or demo). "
                    "Day 6-7: Show it to 5 people and ask for feedback. "
                    "Include the most common mistake people make in week 1 (trying all streams at once)."
                ),
            },
            {
                "heading": "Days 8-21: Launch",
                "prompt": (
                    "Write 350 words on the launch phase: "
                    "Week 2: Outreach — send 20 personalized messages to potential clients/buyers. "
                    "Week 3: Iterate — use feedback to improve your offer, adjust pricing if no responses. "
                    "Include a realistic income expectation: $0-$500 in week 2, $200-$1,500 by end of week 3. "
                    "Explain why most people quit in week 2 and how to push through (the 48-hour rule)."
                ),
            },
            {
                "heading": "Days 22-30: Scale",
                "prompt": (
                    "Write 350 words on scaling in the final week: once you have 1-2 paying clients or sales, "
                    "double down on what worked, automate your outreach with the marketing agent system, "
                    "raise prices 20%, and set a 90-day revenue goal. "
                    "End with Frank's personal challenge to the reader: "
                    "'DM me on LinkedIn when you hit your first $1,000. I read every message.' "
                    "Include the LinkedIn URL: linkedin.com/in/frankgerv"
                ),
            },
            {
                "heading": "Resources & Next Steps",
                "prompt": (
                    "Write 250 words listing key resources: Anthropic Console, Claude API docs, "
                    "Dify.ai, n8n.io, Gumroad, Beehiiv, Upwork, Alpaca Markets (for trading bot). "
                    "Include the Nova Dev Automation upsell: "
                    "'Want us to build this for you? Visit novadevautomation.com. "
                    "Use code NOVAPDF20 for 20% off your first month.' "
                    "End with a thank-you and a call to leave a review on Gumroad."
                ),
            },
        ],
    },
]
