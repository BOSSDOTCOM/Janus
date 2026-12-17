Get-Date -Format o
Get-CimInstance Win32_OperatingSystem | Select-Object Caption,Version,BuildNumber,TotalVisibleMemorySize,FreePhysicalMemory | Format-List
Get-CimInstance Win32_Processor | Select-Object Name,NumberOfCores,NumberOfLogicalProcessors,CurrentClockSpeed,MaxClockSpeed,L2CacheSize,L3CacheSize | Format-List
Get-CimInstance Win32_ComputerSystem | Select-Object NumberOfProcessors,TotalPhysicalMemory,HypervisorPresent | Format-List
Get-CimInstance Win32_PhysicalMemory | Select-Object Capacity,Speed,ConfiguredClockSpeed | Format-Table
Get-CimInstance Win32_VideoController | Select-Object Name,DriverVersion,CurrentHorizontalResolution,CurrentVerticalResolution | Format-List
Get-CimInstance Win32_PerfFormattedData_Counters_ProcessorInformation | Select-Object Name,ProcessorFrequency,PercentProcessorPerformance,PercentProcessorTime,PercentofMaximumFrequency | Format-Table
Get-Process -Id $PID | Select-Object ProcessorAffinity,PriorityClass | Format-List
powercfg /getactivescheme
clang++ --version
python -V
if (Get-Command nvidia-smi -ErrorAction SilentlyContinue){nvidia-smi --query-gpu=name,driver_version,memory.total,temperature.gpu,power.draw --format=csv}
if (Get-Command wpr -ErrorAction SilentlyContinue){wpr -pmcsources}
Get-Command xperf,AMDProfiler,uProf,AMDuProfCLI,perf,llvm-objdump -ErrorAction SilentlyContinue | Select-Object Name
