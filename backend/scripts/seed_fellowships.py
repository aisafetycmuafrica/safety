"""
Seed the jobs table with well-known AI safety fellowships and programs.
Run once: python -m scripts.seed_fellowships
"""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from models.database import init_db, SessionLocal, Job

FELLOWSHIPS = [
    {
        "title": "MATS (ML Alignment Theory Scholars) Fellowship",
        "organization": "MATS",
        "location": "Berkeley, CA",
        "job_type": "fellowship",
        "deadline": "Rolling (cohorts every ~4 months)",
        "description": "Intensive research mentorship program pairing scholars with top alignment researchers. Covers interpretability, agent foundations, governance, and more. Stipend provided.",
        "link": "https://matsprogram.org",
    },
    {
        "title": "SERI MATS Winter/Summer Fellowship",
        "organization": "Stanford Existential Risks Initiative",
        "location": "Stanford, CA / Remote",
        "job_type": "fellowship",
        "deadline": "Varies by cohort",
        "description": "Research fellowship focused on existential risk reduction, including AI safety. Open to graduate students and early-career researchers.",
        "link": "https://existentialrisks.stanford.edu",
    },
    {
        "title": "Open Philanthropy AI Fellowship",
        "organization": "Open Philanthropy",
        "location": "Remote / Flexible",
        "job_type": "fellowship",
        "deadline": "Annual cycle",
        "description": "Multi-year fellowship supporting PhD students working on AI safety and alignment research. Covers tuition, stipend, and research expenses.",
        "link": "https://www.openphilanthropy.org/focus/transformative-artificial-intelligence/",
    },
    {
        "title": "LTFF (Long-Term Future Fund) Grant",
        "organization": "Effective Ventures",
        "location": "Remote / Global",
        "job_type": "fellowship",
        "deadline": "Rolling applications",
        "description": "Grants for individuals and projects working on reducing existential risk from AI. Supports independent researchers, upskilling, and new projects.",
        "link": "https://funds.effectivealtruism.org/funds/far-future",
    },
    {
        "title": "ARC Evals Fellowship",
        "organization": "Alignment Research Center (ARC)",
        "location": "Berkeley, CA",
        "job_type": "fellowship",
        "deadline": "Rolling",
        "description": "Research fellowship focused on evaluating frontier AI models for dangerous capabilities. Work on red-teaming and safety evaluations.",
        "link": "https://evals.alignment.org",
    },
    {
        "title": "Anthropic Alignment Research Internship",
        "organization": "Anthropic",
        "location": "San Francisco, CA",
        "job_type": "fellowship",
        "deadline": "Annual cycle (Fall/Spring)",
        "description": "Research internship at Anthropic focused on interpretability, RLHF, Constitutional AI, and alignment. Open to PhD students and exceptional undergrads.",
        "link": "https://anthropic.com/careers",
    },
    {
        "title": "DeepMind Safety Research Internship",
        "organization": "Google DeepMind",
        "location": "London, UK / Mountain View, CA",
        "job_type": "fellowship",
        "deadline": "Annual cycle",
        "description": "Research internship in DeepMind's safety team covering scalable oversight, reward modeling, AI ethics, and alignment theory.",
        "link": "https://deepmind.google/careers/internships/",
    },
    {
        "title": "Redwood Research Fellowship",
        "organization": "Redwood Research",
        "location": "Berkeley, CA",
        "job_type": "fellowship",
        "deadline": "Rolling",
        "description": "Research fellowship in applied alignment, focusing on interpretability and adversarial training techniques for safer AI systems.",
        "link": "https://redwoodresearch.org",
    },
    {
        "title": "CHAI Undergraduate / Graduate Fellowship",
        "organization": "Center for Human-Compatible AI (CHAI)",
        "location": "Berkeley, CA",
        "job_type": "fellowship",
        "deadline": "Semester-based",
        "description": "Research fellowship at UC Berkeley's CHAI working on value alignment, cooperative AI, and human-AI interaction under Stuart Russell's group.",
        "link": "https://humancompatible.ai/jobs",
    },
    {
        "title": "GovAI Summer / Winter Fellowship",
        "organization": "Centre for the Governance of AI (GovAI)",
        "location": "Oxford, UK / Remote",
        "job_type": "fellowship",
        "deadline": "Annual (Dec / Jun)",
        "description": "Research fellowship in AI governance, compute governance, international AI policy, and regulatory analysis. Produces publishable policy research.",
        "link": "https://governance.ai/research-fellowship",
    },
    {
        "title": "Apart Research Fellowship",
        "organization": "Apart Research",
        "location": "Remote / Global",
        "job_type": "fellowship",
        "deadline": "Rolling (hackathon-based)",
        "description": "Short-term research sprints and fellowship opportunities in AI safety. Open to researchers at all levels. Hackathons run regularly.",
        "link": "https://apartresearch.com",
    },
    {
        "title": "80,000 Hours AI Safety Career Advising",
        "organization": "80,000 Hours",
        "location": "Remote / Global",
        "job_type": "fellowship",
        "deadline": "Rolling",
        "description": "One-on-one career advising for people pivoting into AI safety careers. Free service helping with networking, skill-building, and job placement.",
        "link": "https://80000hours.org/speak-with-us/",
    },
    {
        "title": "CAIS Philosophy Fellowship",
        "organization": "Center for AI Safety (CAIS)",
        "location": "San Francisco, CA / Remote",
        "job_type": "fellowship",
        "deadline": "Annual cycle",
        "description": "Fellowship for philosophers working on conceptual and ethical dimensions of AI safety, risk reduction, and long-term AI governance.",
        "link": "https://safe.ai/fellowship",
    },
    {
        "title": "FLI PhD Fellowship in AI Existential Safety",
        "organization": "Future of Life Institute",
        "location": "Remote / Global",
        "job_type": "fellowship",
        "deadline": "Annual cycle",
        "description": "Multi-year funding for PhD students researching AI existential risk. Covers stipend, tuition, and conference travel.",
        "link": "https://futureoflife.org/grants/",
    },
    {
        "title": "Conjecture Alignment Research Fellowship",
        "organization": "Conjecture",
        "location": "London, UK",
        "job_type": "fellowship",
        "deadline": "Rolling",
        "description": "Research fellowship at Conjecture working on cognitive emulation, alignment theory, and safety-first AI development approaches.",
        "link": "https://conjecture.dev/careers",
    },
]


def seed():
    init_db()
    db = SessionLocal()
    added = 0
    for f in FELLOWSHIPS:
        existing = db.query(Job).filter(Job.link == f["link"], Job.title == f["title"]).first()
        if not existing:
            db.add(Job(**f))
            added += 1
            print(f"  + {f['title']}")
        else:
            print(f"  ✓ {f['title']} (already exists)")
    db.commit()
    db.close()
    print(f"\nDone — added {added} new fellowships ({len(FELLOWSHIPS)} total in seed)")


if __name__ == "__main__":
    seed()
