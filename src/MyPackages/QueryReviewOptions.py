# SPDX-License-Identifier: GPL-3.0-or-later
"""
Options of the review of the queries before they run (``core.queryReview``): its rules and whether
the user is asked. This module imports no Qt, so the command line uses it too.
"""
from MyPackages.AdminPolicy import AdminPolicy
from MyPackages.core.queryReview import defaultReviewRules, reviewRules

#Settings of the review of the queries before they run
queryReviewRulesSetting = 'query-review-rules'
queryReviewConfirmSetting = 'query-review-confirm'

def resolveQueryReview(userSettings: dict | None, policy: AdminPolicy | None = None) -> tuple[list, bool, list]:
    """
    Return the rules of the review of the queries, whether the user is asked before a query
    with a finding runs, and the problems found.

    Args:
        userSettings (dict | None): The user's ``config_app.yaml``.
        policy (AdminPolicy | None): The administrator's policy; read from the system when None.

    Returns:
        tuple[list[str], bool, list[str]]: The rules (``query-review-rules``), the confirmation
        (``query-review-confirm``) and the warnings, to be logged by the caller.
    """
    if policy is None:
        policy = AdminPolicy()
    rules, _ = policy.resolveList(queryReviewRulesSetting, userSettings, list(defaultReviewRules),
                                  allowed=reviewRules)
    confirm, _ = policy.resolveBool(queryReviewConfirmSetting, userSettings, True)
    return rules, confirm, list(policy.warnings)
