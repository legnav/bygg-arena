--Automatisk generert SQL-script som laster prosessbibliotek
--Genereringstidspunkt: 2012.10.09 15:04
spool processbase_&_CONNECT_IDENTIFIER..lst
set scan off
set echo on
set serveroutput on size 1000000
BEGIN
   dbms_java.set_output(1000000);
   siamo_admin.loadprocesslibrary('ProcessLibrary');
END;
/
commit;
spool off

