# Domain research

This is desk research and product synthesis; no construction professional interviews are claimed.

Construction teams manage a distributed record of prime contracts, drawings, technical specifications, addenda, subcontracts, submittals, schedules, change orders and RFIs. The hard problem is not merely search: the reviewer must understand document hierarchy, scope, dates, revisions and who has authority to clarify a requirement.

RFIs are clarification requests used when contract documents are ambiguous, inconsistent, or incomplete. A useful RFI states the question, context, affected scope, relevant references, and potential impact without silently converting uncertainty into an engineering decision. Addenda and later revisions can supersede earlier requirements, so retrieval must preserve revision metadata and avoid mixing project families.

Procore's official developer documentation describes REST APIs as transactional APIs for reading and creating/updating records, with OAuth 2.0 through a Data Connector. The integration design therefore separates document intelligence from transactional writes and requires explicit customer authorization before external actions. Sources: [Procore API introduction](https://developers.procore.com/documentation/content/introduction) and [API usage guidelines](https://developers.procore.com/documentation/content/api-usage-guidelines).

