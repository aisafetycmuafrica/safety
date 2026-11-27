"""
Seed the organizations table with well-known AI safety organizations.
Run once: python -m scripts.seed_organizations
"""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from models.database import init_db, SessionLocal, Organization

ORGANIZATIONS = [
    {
        "name": "Anthropic",
        "org_type": "lab",
        "focus": "AI safety research, Constitutional AI, interpretability",
        "location": "San Francisco, CA",
        "description": "AI safety company building reliable, interpretable, and steerable AI systems. Creators of Claude.",
        "link": "https://anthropic.com",
    },
    {
        "name": "OpenAI Safety",
        "org_type": "lab",
        "focus": "Alignment research, RLHF, safety systems",
        "location": "San Francisco, CA",
        "description": "OpenAI's safety team works on alignment, red-teaming, and ensuring safe deployment of frontier models.",
        "link": "https://openai.com/safety",
    },
    {
        "name": "Google DeepMind Safety",
        "org_type": "lab",
        "focus": "Scalable oversight, reward modeling, AI ethics",
        "location": "London, UK",
        "description": "DeepMind's safety research focuses on technical alignment, evaluation, and responsible development of AGI.",
        "link": "https://deepmind.google/safety",
    },
    {
        "name": "MIRI (Machine Intelligence Research Institute)",
        "org_type": "nonprofit",
        "focus": "Agent foundations, alignment theory, mathematical foundations",
        "location": "Berkeley, CA",
        "description": "Nonprofit research institute focused on ensuring smarter-than-human AI has a positive impact. Pioneers of alignment research.",
        "link": "https://intelligence.org",
    },
    {
        "name": "Center for AI Safety (CAIS)",
        "org_type": "nonprofit",
        "focus": "AI risk reduction, safety benchmarks, field-building",
        "location": "San Francisco, CA",
        "description": "Nonprofit reducing societal-scale risks from AI through research, field-building, and governance.",
        "link": "https://safe.ai",
    },
    {
        "name": "Alignment Research Center (ARC)",
        "org_type": "nonprofit",
        "focus": "Alignment theory, eliciting latent knowledge, AI control",
        "location": "Berkeley, CA",
        "description": "Nonprofit focused on theoretical alignment research, particularly eliciting latent knowledge and AI evaluations.",
        "link": "https://alignment.org",
    },
    {
        "name": "Redwood Research",
        "org_type": "nonprofit",
        "focus": "Interpretability, adversarial training, applied alignment",
        "location": "Berkeley, CA",
        "description": "Applied alignment research lab working on interpretability and techniques to make AI systems safer.",
        "link": "https://redwoodresearch.org",
    },
    {
        "name": "MATS (ML Alignment Theory Scholars)",
        "org_type": "nonprofit",
        "focus": "Mentorship, alignment research training, field-building",
        "location": "Berkeley, CA",
        "description": "Research training program pairing scholars with top alignment researchers for mentored research projects.",
        "link": "https://matsprogram.org",
    },
    {
        "name": "Center for Human-Compatible AI (CHAI)",
        "org_type": "nonprofit",
        "focus": "Value alignment, cooperative AI, human-AI interaction",
        "location": "Berkeley, CA",
        "description": "UC Berkeley research center focused on ensuring AI systems are beneficial to humans. Founded by Stuart Russell.",
        "link": "https://humancompatible.ai",
    },
    {
        "name": "Future of Life Institute (FLI)",
        "org_type": "policy",
        "focus": "AI governance, existential risk policy, open letters",
        "location": "Boston, MA",
        "description": "Nonprofit working to reduce global catastrophic and existential risks from advanced technologies, particularly AI.",
        "link": "https://futureoflife.org",
    },
    {
        "name": "Centre for the Governance of AI (GovAI)",
        "org_type": "policy",
        "focus": "AI governance research, policy analysis, compute governance",
        "location": "Oxford, UK",
        "description": "Research centre generating and disseminating knowledge to better govern AI for the benefit of humanity.",
        "link": "https://governance.ai",
    },
    {
        "name": "AI Safety Institute (UK AISI)",
        "org_type": "policy",
        "focus": "AI evaluation, frontier model testing, safety standards",
        "location": "London, UK",
        "description": "UK government body responsible for evaluating advanced AI systems for safety risks.",
        "link": "https://aisi.gov.uk",
    },
    {
        "name": "US AI Safety Institute (US AISI)",
        "org_type": "policy",
        "focus": "AI safety standards, evaluation frameworks, NIST collaboration",
        "location": "Washington, DC",
        "description": "US government institute within NIST developing guidelines and standards for AI safety evaluation.",
        "link": "https://www.nist.gov/artificial-intelligence/ai-safety-institute",
    },
    {
        "name": "Partnership on AI",
        "org_type": "policy",
        "focus": "Responsible AI practices, multi-stakeholder governance",
        "location": "San Francisco, CA",
        "description": "Multi-stakeholder organization bringing together diverse voices to realize AI's promise for people and society.",
        "link": "https://partnershiponai.org",
    },
    {
        "name": "80,000 Hours",
        "org_type": "nonprofit",
        "focus": "AI safety career guidance, effective altruism, job board",
        "location": "Oxford, UK",
        "description": "Nonprofit providing career advice for people who want to help solve the world's most pressing problems, including AI safety.",
        "link": "https://80000hours.org",
    },
    {
        "name": "Conjecture",
        "org_type": "lab",
        "focus": "Alignment research, cognitive emulation, safety-focused AI development",
        "location": "London, UK",
        "description": "AI safety company working on alignment research and building safety-first AI systems.",
        "link": "https://conjecture.dev",
    },
    {
        "name": "EleutherAI",
        "org_type": "nonprofit",
        "focus": "Open-source AI, interpretability research, democratized safety",
        "location": "Remote / Global",
        "description": "Grassroots collective of researchers working on open-source AI and interpretability research.",
        "link": "https://eleuther.ai",
    },
    {
        "name": "Apart Research",
        "org_type": "nonprofit",
        "focus": "AI safety hackathons, research sprints, community building",
        "location": "Remote / Global",
        "description": "Organizes AI safety research hackathons and sprints to accelerate alignment research.",
        "link": "https://apartresearch.com",
    },
]


def seed():
    init_db()
    db = SessionLocal()
    added = 0
    for org in ORGANIZATIONS:
        existing = db.query(Organization).filter(Organization.name == org["name"]).first()
        if not existing:
            db.add(Organization(**org))
            added += 1
            print(f"  + {org['name']}")
        else:
            print(f"  ✓ {org['name']} (already exists)")
    db.commit()
    db.close()
    print(f"\nDone — added {added} new organizations ({len(ORGANIZATIONS)} total in seed)")


if __name__ == "__main__":
    seed()
