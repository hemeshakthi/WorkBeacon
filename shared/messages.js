'use strict';

/**
 * Typed Runtime Message Definitions for Ark Abroad Career Intelligence
 */
const MessageTypes = {
  // Context and Tab
  GET_ACTIVE_TAB_CONTEXT: 'GET_ACTIVE_TAB_CONTEXT',
  TAB_CONTEXT_UPDATED:    'TAB_CONTEXT_UPDATED',
  CAPTURE_ACTIVE_TAB:     'CAPTURE_ACTIVE_TAB',

  // Side Panel
  OPEN_SIDE_PANEL:        'OPEN_SIDE_PANEL',

  // Draft & Generation
  GENERATE_OUTREACH:      'GENERATE_OUTREACH',
  VALIDATE_MESSAGE:       'VALIDATE_MESSAGE',
  TEST_API_KEY:           'TEST_API_KEY',

  // CRM & Pipeline
  SAVE_CONTACT:           'SAVE_CONTACT',
  UPDATE_CONTACT_STAGE:   'UPDATE_CONTACT_STAGE',
  GET_CONTACTS:           'GET_CONTACTS',

  // Work Rights & Alarms
  RECORD_WORK_SHIFT:      'RECORD_WORK_SHIFT',
  SET_REMINDER:           'SET_REMINDER',
  GET_REMINDERS:          'GET_REMINDERS'
};

if (typeof module !== 'undefined' && module.exports) {
  module.exports = { MessageTypes };
}
