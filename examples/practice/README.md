# Practice case

One invented case in all three programs: a pension company under DORA, its IT supplier, and the subcontractors that run
the operation. The data, the [exercise](exercise.da.md) and the [answers](answers.da.md) are in Danish.

    py examples/practice/make_practice.py D:\practice

It needs ContractMesh, AssuranceMesh and RiskMesh in the same Python, and writes only to the new folder it is given.
`tests/test_practice.py` checks that each thing the answers name is there. CoreMesh's CI does not have the three
programs, so it skips that test: run it locally after changing the case or a program's service layer.
