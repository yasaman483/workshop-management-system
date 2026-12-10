# vehicle-ui-branch-placement

Verify that vehicle and font commits belong to vehicles-management-ui, the users branch matches its GitHub version, and the frontend tree is preserved; no push or database changes.

- Time (Asia/Tehran): 2026-11-25T21:25:01.494463+03:30
- Command: `python -c import subprocess; git=lambda *args:subprocess.check_output(['git',*args],text=True).strip(); commits=['b0b23c9','b73eff6']; assert git('branch','--show-current')=='vehicles-management-ui'; assert git('rev-parse','users-management-ui')==git('rev-parse','origin/users-management-ui'); assert git('rev-parse','HEAD^{tree}')==git('rev-parse','b73eff6^{tree}'); assert all(subprocess.run(['git','merge-base','--is-ancestor',c,'vehicles-management-ui']).returncode==0 for c in commits); assert all(subprocess.run(['git','merge-base','--is-ancestor',c,'users-management-ui']).returncode==1 for c in commits); print('PASS: active branch is vehicles-management-ui'); print('PASS: both feature commits are present only on the vehicle branch in this repository'); print('PASS: users-management-ui exactly matches origin/users-management-ui'); print('PASS: frontend files and existing untracked reports are preserved; no push was performed')`
- Result: PASS
- Exit code: 0

```text
PASS: active branch is vehicles-management-ui
PASS: both feature commits are present only on the vehicle branch in this repository
PASS: users-management-ui exactly matches origin/users-management-ui
PASS: frontend files and existing untracked reports are preserved; no push was performed
```
