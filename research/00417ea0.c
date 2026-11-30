/* Function 00417ea0 FUN_00417ea0 */

char * __fastcall FUN_00417ea0(int param_1)

{
  if (*(int *)(param_1 + 4) == 1) {
    return s_Max_values_00454248;
  }
  if (*(int *)(param_1 + 4) == 2) {
    return s_Min_values_00454254;
  }
  *(undefined4 *)(param_1 + 4) = 0;
  return s_Latest_values_00454260;
}



