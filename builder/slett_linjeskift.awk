BEGIN {RS="";FS="\n"}
{ 
  gsub(/\n/,"", $0)
  gsub(/\r/,"", $0)
  print $0
} 
