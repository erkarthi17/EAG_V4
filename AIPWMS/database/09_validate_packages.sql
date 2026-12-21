-- Run while connected as AIPWMS after 05_create_packages.sql.
WHENEVER SQLERROR EXIT SQL.SQLCODE

SELECT OBJECT_NAME, OBJECT_TYPE, STATUS
FROM USER_OBJECTS
WHERE OBJECT_NAME IN (
  'PKG_AIPWMS_ALLOCATION',
  'PKG_AIPWMS_INTERFACE',
  'PKG_AIPWMS_MONITORING',
  'PKG_AIPWMS_AUDIT'
)
ORDER BY OBJECT_NAME, OBJECT_TYPE;

VAR allocation_rc REFCURSOR
EXEC PKG_AIPWMS_ALLOCATION.ANALYSE_ALLOCATION_FAILURE('SYN-ALLOC-001', :allocation_rc)
PRINT allocation_rc

VAR inactivity_rc REFCURSOR
EXEC PKG_AIPWMS_INTERFACE.ANALYSE_INTERFACE_STATUS('IF-SYN-001', :inactivity_rc)
PRINT inactivity_rc

VAR reprocess_rc REFCURSOR
EXEC PKG_AIPWMS_INTERFACE.CHECK_REPROCESS_ELIGIBILITY('IF-SYN-002', :reprocess_rc)
PRINT reprocess_rc

VAR monitoring_rc REFCURSOR
EXEC PKG_AIPWMS_MONITORING.GET_PROCESSING_INACTIVITY(30, :monitoring_rc)
PRINT monitoring_rc

VAR exceptions_rc REFCURSOR
EXEC PKG_AIPWMS_MONITORING.GET_OPERATIONAL_EXCEPTIONS(:exceptions_rc)
PRINT exceptions_rc

DECLARE
  l_investigation_id VARCHAR2(40);
  l_final_result CLOB := TO_CLOB('Phase 2 package validation completed');
BEGIN
  PKG_AIPWMS_AUDIT.START_INVESTIGATION(
    l_investigation_id,
    'SES-PHASE2-VALIDATION',
    'VALIDATION');

  PKG_AIPWMS_AUDIT.RECORD_EXECUTION(
    l_investigation_id,
    'VALIDATION_AGENT',
    'VALIDATION_QUERY',
    'SUCCESS',
    TO_CLOB('Phase 2 package validation'),
    TO_CLOB('Allocation, interface, monitoring and audit packages exercised'),
    NULL);

  PKG_AIPWMS_AUDIT.COMPLETE_INVESTIGATION(
    l_investigation_id,
    'COMPLETED',
    l_final_result);
END;
/

VAR investigation_rc REFCURSOR
EXEC PKG_AIPWMS_AUDIT.GET_INVESTIGATION_HISTORY(10, :investigation_rc)
PRINT investigation_rc
