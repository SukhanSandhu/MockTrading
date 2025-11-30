# GitHub Authentication Setup

## Problem
GitHub no longer accepts passwords for Git operations. You need to use a **Personal Access Token (PAT)**.

## Solution: Create and Use Personal Access Token

### Step 1: Create Personal Access Token on GitHub

1. **Go to GitHub Settings:**
   - Click your profile picture (top right)
   - Click **Settings**
   - Scroll down to **Developer settings** (left sidebar)
   - Click **Personal access tokens**
   - Click **Tokens (classic)** or **Fine-grained tokens**

2. **Generate New Token:**
   - Click **Generate new token** → **Generate new token (classic)**
   - **Note**: Give it a name like "Assignment Repository"
   - **Expiration**: Choose duration (90 days, 1 year, or no expiration)
   - **Select scopes**: Check at minimum:
     - ✅ `repo` (Full control of private repositories)
     - ✅ `workflow` (if you plan to use GitHub Actions)

3. **Generate and Copy Token:**
   - Click **Generate token** at the bottom
   - **IMPORTANT**: Copy the token immediately! You won't see it again.
   - It will look like: `ghp_xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx`

### Step 2: Use Token for Authentication

#### Option A: Use Token in URL (Recommended for one-time push)

```powershell
# Replace YOUR_TOKEN with your actual token
git remote set-url origin https://YOUR_TOKEN@github.com/SukhanSandhu/MockTrading.git

# Then push
git push -u origin main
```

#### Option B: Use Git Credential Manager (Recommended for ongoing use)

When you push, Git will prompt for credentials:
- **Username**: Your GitHub username (`SukhanSandhu`)
- **Password**: Paste your Personal Access Token (NOT your GitHub password)

```powershell
git push -u origin main
# When prompted:
# Username: SukhanSandhu
# Password: ghp_xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx (your token)
```

#### Option C: Store Credentials (Windows)

```powershell
# Configure Git Credential Manager
git config --global credential.helper wincred

# Then push (will prompt once, then remember)
git push -u origin main
```

### Step 3: Verify Push

After successful push, verify on GitHub:
- Go to: https://github.com/SukhanSandhu/MockTrading
- Check that all files are present

## Alternative: Use SSH Instead of HTTPS

If you prefer SSH (no token needed after setup):

### 1. Generate SSH Key (if you don't have one):
```powershell
ssh-keygen -t ed25519 -C "your_email@example.com"
# Press Enter to accept default location
# Optionally set a passphrase
```

### 2. Add SSH Key to GitHub:
```powershell
# Copy your public key
cat ~/.ssh/id_ed25519.pub
# Copy the output
```

Then on GitHub:
- Settings → SSH and GPG keys → New SSH key
- Paste your public key
- Save

### 3. Change Remote URL to SSH:
```powershell
git remote set-url origin git@github.com:SukhanSandhu/MockTrading.git
git push -u origin main
```

## Troubleshooting

### If you get "remote: Invalid username or token":
- Make sure you're using the token, not your password
- Check that the token has `repo` scope
- Verify the token hasn't expired

### If you get "Permission denied":
- Check that you have write access to the repository
- Verify the repository exists and you're the owner/collaborator

### If token doesn't work:
- Generate a new token
- Make sure to copy the entire token (starts with `ghp_`)
- Try using SSH instead

## Security Notes

⚠️ **Never commit tokens to your repository!**
- Tokens in code will be visible to anyone with access
- If you accidentally commit a token, revoke it immediately on GitHub
- Use environment variables or Git credential manager instead

