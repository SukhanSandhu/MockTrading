# Repository Setup Instructions

This document provides instructions for setting up and pushing your assignment repository to GitHub/GitLab.

## Current Status

✅ Git repository initialized
✅ All source code committed
✅ Data files included
✅ .gitignore configured

## Next Steps: Push to Remote Repository

### Option 1: GitHub

1. **Create a new repository on GitHub:**
   - Go to https://github.com/new
   - Repository name: `trading-strategy-simulator` (or your preferred name)
   - Description: "Trading Strategy Simulator - Assignment Submission"
   - Choose **Private** or **Public** (as per assignment requirements)
   - **DO NOT** initialize with README, .gitignore, or license
   - Click "Create repository"

2. **Connect local repository to GitHub:**
   ```bash
   git remote add origin https://github.com/YOUR_USERNAME/YOUR_REPO_NAME.git
   ```

3. **Push to GitHub:**
   ```bash
   git branch -M main
   git push -u origin main
   ```

### Option 2: GitLab

1. **Create a new project on GitLab:**
   - Go to https://gitlab.com/projects/new
   - Project name: `trading-strategy-simulator`
   - Visibility: Private or Public
   - **DO NOT** initialize with README
   - Click "Create project"

2. **Connect local repository to GitLab:**
   ```bash
   git remote add origin https://gitlab.com/YOUR_USERNAME/YOUR_REPO_NAME.git
   ```

3. **Push to GitLab:**
   ```bash
   git branch -M main
   git push -u origin main
   ```

## Repository Contents

The repository includes:

- ✅ **Source Code**: All Python source files in `src/` directory
- ✅ **Main Entry Point**: `main.py`
- ✅ **Configuration**: `config.yaml`
- ✅ **Documentation**: `README.md`, `TESTING_GUIDE.md`
- ✅ **Requirements**: `requirements.txt`
- ✅ **Data Files**: `Contract_File.csv`, `One_Day_Data_For_Simulaion.pkl`
- ✅ **Assignment Document**: `Assignment.docx`
- ✅ **Git Configuration**: `.gitignore`, `.gitattributes`

**Excluded** (via .gitignore):
- Log files (`logs/**/*.log`, `logs/**/*.txt`)
- Python cache (`__pycache__/`)
- Virtual environments (`venv/`, `env/`)
- IDE files (`.vscode/`, `.idea/`)

## Verification

After pushing, verify your repository contains:

```bash
# Check repository status
git status

# View commit history
git log --oneline

# View remote repository
git remote -v
```

## Submission Checklist

Before submitting, ensure:

- [ ] All source code is committed
- [ ] README.md is up-to-date with testing instructions
- [ ] Repository is pushed to remote (GitHub/GitLab)
- [ ] Repository is accessible to evaluators (public or shared)
- [ ] All required files are present
- [ ] No sensitive information in code or config files

## Troubleshooting

### If you get authentication errors:
```bash
# Use personal access token instead of password
# GitHub: Settings > Developer settings > Personal access tokens
# GitLab: User Settings > Access Tokens
```

### If you need to update .gitignore:
```bash
# Edit .gitignore, then:
git add .gitignore
git commit -m "Update .gitignore"
git push
```

### If you need to exclude large files:
```bash
# Add to .gitignore, then:
git rm --cached <filename>
git commit -m "Remove large file from tracking"
git push
```

