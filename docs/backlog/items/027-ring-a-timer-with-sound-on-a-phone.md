# 027. Ring a timer with sound on a phone that is set to vibrate

- **Status:** Open
- **Closed:** none
- **Opened:** 2026-12-25

A timer of the Android [application](../../components/application.md#the-timers) made no sound on the owner's phone when the phone was set to vibrate. The phone is a Samsung with Android 16, and the application was release 1.0.0. The owner found it on 2026-12-25, in the trial of the first release:

- **With the sound on,** a timer rang with the phone's alarm sound, with the screen locked. With release 1.0.1 one rang with another application open too.
- **With the phone set to vibrate,** a timer that ended only vibrated.
- **The phone's own clock rang in that mode,** when its timer ended.

Whether the same holds with the phone set to mute was not tried, nor on a phone of another maker.

A timer rings by a notification. Its kind of notification, `timers-ring` in `TimerBell.kt`, names the phone's alarm sound and the usage of an alarm, so that the phone plays it at the alarms' volume. The application was written on the belief that a phone which is set to vibrate or to silent still plays such a sound, and its pages said so. This phone does not, and no application can make a phone play a notification's sound.

The phone's clock rings because it plays the sound itself, in a service that runs while the alarm rings. The application has no service, by its own choice: [ADR 0021](../../adr/0021-a-native-android-application-packs-the-recipes-and.md) lets it ask for what shows a notification and for what rings at the right minute, and says that another permission is a new decision. A service that plays a sound needs the permission to run in the foreground, with its kind. A window that opens over the lock screen and plays the sound needs the permission for that. `BuiltFileTest` fails on both today, and names them.

The guide and troubleshooting say what a reader does meanwhile: keep the phone's sound on while a timer runs ([Use the application](../../guides/use-the-application.md#6-let-a-steps-time-ring)).

No session hears a timer, and no emulator of the workflow is a Samsung phone. So whatever is built is heard by the owner on a phone before it is released.

**What would close it:** the owner decides whether the application may play a timer's sound itself, and so ask for one more permission. If so, an ADR beside ADR 0021 names the permission, and a timer that ends rings with the phone's alarm sound on a phone that is set to vibrate, as the phone's own clock does, until it is stopped. `TimerBellTest` holds what the phone is told, `BuiltFileTest` and `tests/test_android.py` the new permission and no other, and the owner hears it on the Samsung phone. If not, the item is closed as it stands, with the guide's sentence as the answer.
