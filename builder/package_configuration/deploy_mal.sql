SET SERVEROUTPUT ON SIZE 1000000
SET ECHO ON
-------------------------------------------------------------------------------
-- Kildefil          : deploy_mal.sql
-- Kjøres som        : siamo
-- Kjøretid          : under 1 min
-- Laget av          : $Author: n135562 $
-- Revisjon          : $Revision: 2644 $
-- Sist endret       : $Date: 2012-02-27 14:36:30 +0100 (ma, 27 feb 2012) $
-- Beskrivelse       : Script for å legge inn nye maler og oppdatere maler fra filsystem til tabell.
--                     Mappen som brukes lages med create-directory-kommadoene nedenfor om det ikke finnes fra før.
--                     Malen må først kopieres over til server (eget script deploy_mal brukes til dette).
-------------------------------------------------------------------------------
--
-- Hvis ikke DOKUMENTMAL_PATH_NO og DOKUMENTMAL_PATH_NY finnes kan de laged med:
-- CREATE OR REPLACE directory DOKUMENTMAL_PATH_NO AS '&dokumentmal_sti_no';
-- CREATE OR REPLACE directory DOKUMENTMAL_PATH_NY AS '&dokumentmal_sti_ny';
--

DECLARE
  v_bokmaal     VARCHAR2(2)   := 'NO';
  v_nynorsk     VARCHAR2(2)   := 'NY';
  v_dir_bokmaal VARCHAR2(100) := 'DOKUMENTMAL_PATH_NO';
  v_dir_nynorsk VARCHAR2(100) := 'DOKUMENTMAL_PATH_NY';

  PROCEDURE Last_Ny_Mal(p_Mal_Fil IN VARCHAR2, p_directory IN VARCHAR2, p_maalform IN VARCHAR2) IS
    v_kildefil    BFILE;
    v_destinasjon BLOB;
  BEGIN
    v_kildefil := BFILENAME(p_directory, p_mal_fil);
    
    -- Oppdater dokumentmal slik at det ikke kommer constraint error.
    MERGE INTO dokumentmal dokmal
    USING(
      SELECT
        p_mal_fil             AS  filnavn
      FROM DUAL
    ) S
    ON ( 
      dokmal.filnavn    =   S.filnavn
    )
    WHEN NOT MATCHED THEN
    INSERT(
        dokmal.filnavn
      , dokmal.beskrivelse
    )
    VALUES (
        S.filnavn
      , S.filnavn
    );
  
    INSERT INTO dokumentmal_maalform (filnavn, maalform, fil)
    VALUES (p_mal_fil, p_maalform, EMPTY_BLOB())
    RETURNING fil INTO v_destinasjon;
    
    Dbms_Lob.Open(v_kildefil, Dbms_Lob.Lob_Readonly);
    Dbms_Lob.Loadfromfile(v_destinasjon, v_kildefil, Dbms_Lob.GetLength(v_kildefil));
    Dbms_Lob.Close(v_kildefil);
    
  END Last_Ny_Mal;
  
  PROCEDURE Oppdater_Mal(p_Mal_Fil IN VARCHAR2, p_directory IN VARCHAR2, p_maalform IN VARCHAR2) IS
    v_kildefil    BFILE;
    v_destinasjon BLOB;
  BEGIN
    v_kildefil := BFILENAME(p_directory, p_mal_fil);
  
    SELECT fil
    INTO v_destinasjon
    FROM dokumentmal_maalform
    WHERE filnavn = p_Mal_Fil
    AND maalform = p_maalform
    FOR UPDATE
    ;

    Dbms_Lob.Open(v_kildefil, Dbms_Lob.Lob_Readonly);
    Dbms_Lob.Loadfromfile(v_destinasjon, v_kildefil, Dbms_Lob.GetLength(v_kildefil));
    Dbms_Lob.Close(v_kildefil);

  END Oppdater_Mal;

BEGIN
<files>
END;  
/
