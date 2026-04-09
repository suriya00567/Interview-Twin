import pdfplumber
import os
from utils.helpers import get_logger
from services.adaptive_service import get_domain_key

logger = get_logger("resume_service")

class ResumeService:
    def __init__(self):
        self.domain_skills = {
            "software engineer": ["python", "java", "c++", "git", "aws", "docker", "algorithms", "fastapi", "react", "sql"],
            "data analyst": ["sql", "python", "r", "tableau", "excel", "statistics", "machine learning"],
            "frontend developer": ["html", "css", "javascript", "react", "vue", "angular", "ui/ux", "typescript"],
            "backend developer": ["python", "node", "java", "sql", "nosql", "api", "docker", "microservices"],
            "product manager": ["agile", "scrum", "jira", "roadmap", "strategy", "analytics", "cross-functional"],
            "mobile developer": ["swift", "kotlin", "react native", "flutter", "ios", "android", "mobile"],
            "devops engineer": ["aws", "docker", "kubernetes", "ci/cd", "linux", "terraform", "bash", "jenkins"],
            "ai/ml engineer": ["python", "tensorflow", "pytorch", "machine learning", "nlp", "computer vision", "llm"],
            "security engineer": ["pentest", "security", "network", "cryptography", "firewall", "linux", "owasp"],
            "blockchain developer": ["solidity", "web3", "smart contracts", "ethereum", "rust", "crypto"],
            "default": ["customer service", "leadership", "management", "teamwork", "organization", "operations", "communication", "problem solving", "service"]
        }
        logger.info("ResumeService initialized.")

    def analyze_resume(self, pdf_path: str, role: str) -> dict:
        """
        Extracts text from PDF matching skills against the target role.
        """
        logger.info(f"Extracting text from PDF: {pdf_path}")
        try:
            text = self._extract_text(pdf_path)
            if not text:
                return {"skills": [], "skill_match_score": 0.0}
            
            detected_skills = self._extract_skills(text, role)
            match_score = self._calculate_role_match(detected_skills, role, text)
            
            return {
                "skills": detected_skills,
                "skill_match_score": match_score,
                "text": text
            }
        except Exception as e:
            logger.error(f"Resume parsing failed: {str(e)}")
            raise e

    def _extract_text(self, pdf_path: str) -> str:
        text_content = []
        with pdfplumber.open(pdf_path) as pdf:
            for page in pdf.pages:
                page_text = page.extract_text()
                if page_text:
                    text_content.append(page_text)
                    
        return " ".join(text_content).lower()

    def _extract_skills(self, text: str, role: str) -> list:
        # Dynamically fetch skills based on target role
        domain_key = get_domain_key(role)
        target_skills = self.domain_skills.get(domain_key, self.domain_skills["default"])
        
        found_skills = []
        # Support core soft skills implicitly for bonus checks
        all_skills_pool = set(target_skills + ["communication", "problem solving"])
        
        for skill in all_skills_pool:
            if skill in text:
                found_skills.append(skill.title())
        return found_skills

    def _calculate_role_match(self, detected_skills: list, role: str, text: str) -> float:
        """
        Matches extracted skills against expected role heuristics.
        Includes a hardcoded relevance check targeting the specific job title.
        Returns a bounded 0-100 score.
        """
        if not detected_skills:
            return 0.0
            
        role_lower = role.lower()
        core_skills_needed = 0
        
        # Heavy weighting if the role contains technical keywords
        if "engineer" in role_lower or "developer" in role_lower:
            core_skills_needed = 5
        elif "analyst" in role_lower or "data" in role_lower:
            core_skills_needed = 4
        else:
            core_skills_needed = 3
            
        # Differentiate technical from soft skills for scoring
        soft_skills = ["Communication", "Problem Solving"]
        tech_skills_detected = [skill for skill in detected_skills if skill not in soft_skills]
        
        # Cap the multiplier at 1.0 so surplus skills don't artificially blow out the raw score
        tech_match_ratio = min(1.0, len(tech_skills_detected) / core_skills_needed)
        
        # Add a bonus if 'Communication' or 'Problem Solving' is present
        bonus = 0
        if "Communication" in detected_skills: bonus += 12.5
        if "Problem Solving" in detected_skills: bonus += 12.5
        
        # --- HARDCODED JOB TITLE RELEVANCE CHECK ---
        # If the specific job role string (or key words from it) are completely missing
        # from the resume text, aggressively penalize the score.
        role_words = [w for w in role_lower.replace("-", " ").split() if len(w) > 3]
        is_relevant = False
        
        if role_lower in text:
            is_relevant = True
        elif role_words:
            for word in role_words:
                if word in text:
                    is_relevant = True
                    break
        else:
            is_relevant = True # If role is too short to parse words, bypass the trap
            
        if not is_relevant:
            # Completely irrelevant resume
            tech_match_ratio = 0.0
            bonus = 0
            
        raw_score = tech_match_ratio * 75
        
        final_score = min(100.0, raw_score + bonus)
        return round(final_score, 2)

resume_service = ResumeService()
