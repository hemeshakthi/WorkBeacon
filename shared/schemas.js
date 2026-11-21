'use strict';

/**
 * Canonical Entity Schemas & Type Contracts
 * Per Ark Abroad Career Intelligence Specification (Section 4.2)
 */

const Schemas = {
  RelationshipStages: [
    'Unknown',
    'Researched',
    'Drafted',
    'Contacted',
    'Replied',
    'Conversation',
    'Referral',
    'Closed'
  ],

  MessageTypes: [
    'Informational first contact',
    'Alumni first contact',
    'Technical conversation',
    'Post-conversation follow-up',
    'Referral request'
  ],

  Tones: [
    'Neutral',
    'Formal',
    'Casual'
  ],

  VisaSubclasses: [
    { code: '500', name: 'Student visa (subclass 500)', stream: 'Higher Education' },
    { code: '485', name: 'Temporary Graduate (subclass 485)', stream: 'Post-Higher Education Work' },
    { code: '482', name: 'Skills in Demand (subclass 482)', stream: 'Core Skills' },
    { code: '189', name: 'Skilled Independent (subclass 189)', stream: 'Points-tested' },
    { code: '190', name: 'Skilled Nominated (subclass 190)', stream: 'State/Territory' },
    { code: '491', name: 'Skilled Work Regional (subclass 491)', stream: 'Provisional' },
    { code: '010', name: 'Bridging visa A (subclass 010)', stream: 'Standard' }
  ],

  createProvenanceEnvelope(field, value, sourceType, sourceId, evidenceText, status = 'user_confirmed') {
    return {
      field,
      value,
      source_type: sourceType,
      source_id: sourceId,
      evidence_text: evidenceText,
      status,
      captured_at: new Date().toISOString(),
      last_confirmed_at: new Date().toISOString(),
      confidence: 1.0
    };
  }
};

if (typeof module !== 'undefined' && module.exports) {
  module.exports = { Schemas };
}
