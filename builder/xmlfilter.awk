BEGIN                          { printflag = 1
                               }
/<\?xml:stylesheet /           { if(endpattern("\\?>")) next
                                 pattern1 = 1
                               }
/\?>/                          { if (pattern1)
                                 {  pattern1 = 0
                                    printflag = 1
                                    next 
                                 }
                               }
/<\!DOCTYPE /                  { if(endpattern(">")) next
                                   pattern2 = 1
                               }
/>/                            { if (pattern2)
                                 {  pattern2 = 0
                                    printflag = 1
                                    next 
                                 }
                               }
/<author>/                     { if(endpattern("\<\/author\>")) next
                                 pattern3 = 1
                               }
/<\/author>/                   { if (pattern3)
                                 {  pattern3 = 0
                                    printflag = 1
                                    next 
                                 }
                               }
/<processelementannotation /   { if(endpattern("\<\/processelementannotation\>")) next
                                 pattern4 = 1
                               }
/<\/processelementannotation>/ { if (pattern4)
                                 {  pattern4 = 0
                                    printflag = 1
                                    next 
                                 }
                               }
/<description>/                { if(endpattern("\<\/description\>")) next
                                 pattern5 = 1
                               }
/<\/description>/              { if (pattern5)
                                 {  pattern5 = 0
                                    printflag = 1
                                    next 
                                 }
                               }
                               { if (printflag) 
                                 {  gsub("=\"", " = \"")
                                    print
                                 }
                               }

function endpattern(pattern)
{  if (match($0, pattern))
      printflag = 1
   else
      printflag = 0
   return printflag
}
