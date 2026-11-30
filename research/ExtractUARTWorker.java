import ghidra.app.script.GhidraScript;
import ghidra.app.decompiler.*;
import ghidra.program.model.listing.*;
import java.io.*;
public class ExtractUARTWorker extends GhidraScript {
 public void run() throws Exception {
  Function f=currentProgram.getFunctionManager().getFunctionAt(toAddr(0x421240));
  if(f==null){disassemble(toAddr(0x421240));f=createFunction(toAddr(0x421240),"WinALDL_UART_receive_worker");}
  if(f==null)throw new Exception("Cannot create worker function");
  DecompInterface d=new DecompInterface();d.openProgram(currentProgram);
  DecompileResults r=d.decompileFunction(f,60,monitor);
  if(!r.decompileCompleted())throw new Exception(r.getErrorMessage());
  try(PrintWriter w=new PrintWriter(getScriptArgs()[0],"UTF-8")){w.println(r.getDecompiledFunction().getC());}
  d.dispose();println("UART worker exported");
 }
}
