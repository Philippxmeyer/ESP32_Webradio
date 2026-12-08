#include "EncoderInput.h"
EncoderInput* EncoderInput::instance_ = nullptr;
void IRAM_ATTR EncoderInput::interrupt() { instance_->encoder_.readEncoder_ISR(); }
void EncoderInput::begin() {
  instance_ = this;
  encoder_.begin();
  encoder_.setup(interrupt);
  encoder_.disableAcceleration();
}
void EncoderInput::range(long maximum, long value, bool wrap) {
  encoder_.setBoundaries(0, maximum, wrap);
  encoder_.setEncoderValue(value);
  encoder_.encoderChanged();
}
EncoderInput::ButtonEvent EncoderInput::buttonEvent() {
  // Poll and debounce without waiting so holding the button cannot block the UI.
  const uint32_t now = millis();
  const bool down = encoder_.isEncoderButtonDown();
  if (down != rawButton_) {
    rawButton_ = down;
    buttonChangedAt_ = now;
  }
  if (stableButton_ != rawButton_ && uint32_t(now - buttonChangedAt_) >= 30) {
    stableButton_ = rawButton_;
    if (stableButton_) {
      pressedAt_ = now;
      return ButtonEvent::Pressed;
    }
    const bool clicked = !pressHandled_;
    pressHandled_ = false;
    if (clicked) return ButtonEvent::Clicked;
  }
  if (stableButton_ && rawButton_ && !pressHandled_ &&
      uint32_t(now - pressedAt_) >= Config::ENCODER_LONG_PRESS_MS) {
    pressHandled_ = true;
    return ButtonEvent::LongPressed;
  }
  // A consumed press may bounce back up before becoming debounced.
  if (!stableButton_ && !rawButton_ && uint32_t(now - buttonChangedAt_) >= 30)
    pressHandled_ = false;
  return ButtonEvent::None;
}
