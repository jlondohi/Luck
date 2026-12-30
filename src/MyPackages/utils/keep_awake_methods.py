# SPDX-License-Identifier: GPL-3.0-or-later
"""
Settings > Keep computer awake: while it is checked and LUCK is open, the system is asked not to
sleep nor turn the display off (``ScreenAwake``).

The option is off at every start of LUCK, also after a restart made by LUCK itself, and lasts
until LUCK closes: keeping a computer awake changes its power behavior, so it only happens while
the user turned it on in this run of LUCK. The button of the status bar next to the record
button (``bt_keepAwake``) turns it on and off too: it follows the menu entry, with the moon of
LUCK in color while the computer is kept awake and gray otherwise. Its choice is not saved; a ``keepAwake`` value left
in the session settings by an earlier version is ignored and removed. The option is offered
while ``keep-awake-enabled`` of ``config_app.yaml`` is true; an administrator can lock it to
false, which hides the option.

Settings > Show Luck adds the Moon Chase animation while the computer is kept awake
(``MoonChaseController``): the moon becomes a ball and Luck chases it. The choice is kept in the
session settings (``moonChase``, on by default) and the option is offered while
``moon-chase-enabled`` of ``config_app.yaml`` is true, which an administrator can lock too. The
request to the system does not depend on the animation: if the animation cannot be shown, the
computer is still kept awake.
"""
import logging

from PyQt6.QtWidgets import QMessageBox

from MyPackages.AdminPolicy import AdminPolicy

keepAwakeEnabledSetting = 'keep-awake-enabled'
#Session key where earlier versions saved the choice: ignored and removed at start
keepAwakeSessionKey = 'keepAwake'
moonChaseEnabledSetting = 'moon-chase-enabled'
moonChaseSessionKey = 'moonChase'


#Function to know whether the option to keep the computer awake is offered
def resolveKeepAwakeEnabled(userSettings: dict | None, policy: AdminPolicy | None = None) -> tuple[bool, list]:
    """
    Return whether the option to keep the computer awake is offered (``keep-awake-enabled``,
    true by default; an administrator can lock it), and the problems found.

    Args:
        userSettings (dict | None): The user's ``config_app.yaml``.
        policy (AdminPolicy | None): The administrator's policy; read from the system when None.

    Returns:
        tuple[bool, list[str]]: The setting and the warnings, to be logged by the caller.
    """
    if policy is None:
        policy = AdminPolicy()
    enabled, _ = policy.resolveBool(keepAwakeEnabledSetting, userSettings, True)
    return enabled, list(policy.warnings)


#Function to know whether the Moon Chase animation is offered
def resolveMoonChaseEnabled(userSettings: dict | None, policy: AdminPolicy | None = None) -> tuple[bool, list]:
    """
    Return whether Settings > Show Luck is offered (``moon-chase-enabled``, true by default; an
    administrator can lock it), and the problems found.

    Args:
        userSettings (dict | None): The user's ``config_app.yaml``.
        policy (AdminPolicy | None): The administrator's policy; read from the system when None.

    Returns:
        tuple[bool, list[str]]: The setting and the warnings, to be logged by the caller.
    """
    if policy is None:
        policy = AdminPolicy()
    enabled, _ = policy.resolveBool(moonChaseEnabledSetting, userSettings, True)
    return enabled, list(policy.warnings)


#Function to show the option only when it is allowed, and to apply the saved choice
def applyKeepAwakePolicy(self, *args):
    """
    Shows Settings > Keep computer awake only when the policy allows it, unchecked: the option
    starts off at every start, and a choice saved by an earlier version is removed from the
    session settings. Settings > Show Luck follows its own policy and saved choice, and the
    animation starts when both options are on.
    """
    self.actionKeepAwake.setVisible(self.keepAwakeEnabled)
    self.actionKeepAwake.setEnabled(self.keepAwakeEnabled)
    if self.cfg_session.index.pop(keepAwakeSessionKey, None) is not None:
        logging.info('The saved choice to keep the computer awake is ignored: the option starts off')
    self.actionKeepAwake.setChecked(self.screenAwake.isActive)
    offered = self.keepAwakeEnabled and self.moonChaseEnabled
    self.actionMoonChase.setVisible(offered)
    self.actionMoonChase.setEnabled(offered)
    self.actionMoonChase.setChecked(offered and self.cfg_session.index.get(moonChaseSessionKey, True) is not False)
    updateMoonChase(self)
    syncKeepAwakeButton(self)


#Function to show the state of the option in the button of the status bar
def syncKeepAwakeButton(self, *args):
    """
    Gives the button of the status bar the state of Settings > Keep computer awake: shown and
    enabled as the menu entry, checked when it is, with the moon in color (on) or gray (off)
    and a tooltip that says the current state.
    """
    button = self.bt_keepAwake
    action = self.actionKeepAwake
    on = action.isChecked()
    button.setVisible(action.isVisible())
    button.setEnabled(action.isEnabled())
    button.setChecked(on)
    button.setIcon(self.keepAwakeIconOn if on else self.keepAwakeIconOff)
    button.setToolTip(self.i18nNes('tooltips', 'sb13' if on else 'sb12'))


#Function linked to the button of the status bar
def clickKeepAwakeButton(self, *args):
    """
    Turns the option on or off as its menu entry does (one state for both), then shows the
    resulting state in the button: a refused request leaves both off.
    """
    if self.actionKeepAwake.isEnabled():
        self.actionKeepAwake.trigger()
    syncKeepAwakeButton(self)


#Function to turn the option on or off from the menu
def changeKeepAwake(self, checked: bool, *args):
    """
    Asks the system to stay awake, or gives the request back, for this run of LUCK: the choice
    is not saved. When the system accepts no request, the user is told and the option stays off.

    Args:
        checked (bool): True to keep the computer awake.
    """
    if not self.keepAwakeEnabled:
        self.actionKeepAwake.setChecked(False)
        return
    if checked:
        if not self.screenAwake.acquire():
            self.actionKeepAwake.setChecked(False)
            warnKeepAwakeUnavailable(self)
            return
    else:
        self.screenAwake.release()
    self.lbl_status.setText(self.i18nNes('settings', 'keep-awake-on' if checked else 'keep-awake-off'))
    updateMoonChase(self)


#Function to turn the animation on or off from the menu
def changeMoonChase(self, checked: bool, *args):
    """
    Keeps the choice of Settings > Show Luck in the session settings and shows or hides the
    animation (shown only while the computer is kept awake).

    Args:
        checked (bool): True to show Luck while the computer is kept awake.
    """
    if not (self.keepAwakeEnabled and self.moonChaseEnabled):
        self.actionMoonChase.setChecked(False)
        return
    self.cfg_session.index[moonChaseSessionKey] = checked
    self.cfg_session.save()
    updateMoonChase(self)
    if self.screenAwake.isActive:
        self.lbl_status.setText(self.i18nNes('settings', 'moon-chase-on' if checked else 'moon-chase-off'))


#Function to start or stop the animation as the two options say
def updateMoonChase(self, *args):
    """
    Starts the Moon Chase animation when the computer is kept awake and Show Luck is checked,
    and stops it otherwise. Frames that cannot be read leave the animation off (logged); the
    computer is still kept awake.
    """
    wanted = (self.screenAwake.isActive and self.moonChaseEnabled and self.actionMoonChase.isEnabled()
              and self.actionMoonChase.isChecked())
    if wanted and not self.moonChase.isRunning:
        if not self.moonChase.start():
            logging.warning('Moon Chase could not start: the computer is still kept awake')
    elif not wanted and self.moonChase.isRunning:
        self.moonChase.stop()


#Function to tell the user that this system cannot be kept awake
def warnKeepAwakeUnavailable(self, *args):
    """Tells the user that the system did not accept the request to stay awake."""
    msg = QMessageBox(self)
    msg.setStyleSheet(self.dict_styledSheets.get('QMessageBox', ''))
    msg.setWindowIcon(self.icon)
    msg.setIcon(QMessageBox.Icon.Warning)
    msg.setWindowTitle(self.i18nNes('settings', 'keep-awake'))
    msg.setText(self.i18nNes('settings', 'keep-awake-unavailable'))
    msg.setStandardButtons(QMessageBox.StandardButton.Ok)
    msg.exec()


#Function to give the request back when LUCK closes
def releaseKeepAwake(self, *args):
    """
    Stops the animation and gives back the request to keep the computer awake, if one is held
    (LUCK is closing).
    """
    self.moonChase.stop()
    self.screenAwake.release()
