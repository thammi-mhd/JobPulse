import re


SKILL_VOCABULARY = (
    "python", "javascript", "typescript", "java", "c++", "c#", "go", "rust",
    "react", "angular", "vue", "node.js", "fastapi", "django", "flask",
    "sql", "postgresql", "mysql", "mongodb", "redis",
    "aws", "azure", "gcp", "docker", "kubernetes", "terraform",
    "git", "linux", "machine learning", "nlp", "pandas", "numpy",
)


class SkillExtractor:
    def extract(self, text: str) -> list[str]:
        normalized = re.sub(r"[^\w.+#/-]+", " ", text.lower())
        found = []
        for skill in SKILL_VOCABULARY:
            pattern = r"(?<![\w])" + re.escape(skill) + r"(?![\w])"
            if re.search(pattern, normalized):
                found.append(skill)
        return sorted(set(found))