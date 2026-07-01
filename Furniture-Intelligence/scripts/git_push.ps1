param(
    [string]$Remote = "",
    [string]$Branch = "main",
    [string]$CommitMessage = "Update project"
)

if (-not (Get-Command git -ErrorAction SilentlyContinue)) {
    Write-Error "git is not installed or not in PATH. Install Git first."
    exit 1
}

# Ensure script is run from project root
if (-not (Test-Path "./README.md")) {
    Write-Host "It looks like you're not in the project root. Run this script from the repository root." -ForegroundColor Yellow
}

if (-not (Test-Path .git)) {
    git init
}

git add -A

# Commit if there are staged changes
$staged = git diff --cached --name-only
if ([string]::IsNullOrEmpty($staged)) {
    Write-Host "No changes to commit." -ForegroundColor Yellow
} else {
    git commit -m "$CommitMessage"
}

if ($Remote -ne "") {
    $remotes = git remote
    if ($remotes -notcontains "origin") {
        git remote add origin $Remote
    } else {
        git remote set-url origin $Remote
    }
}

if ($Branch -ne "") {
    git branch -M $Branch
}

if ($Remote -ne "") {
    git push -u origin $Branch
} else {
    Write-Host "No remote provided. To push, run: git remote add origin <URL>; git push -u origin $Branch" -ForegroundColor Yellow
}
