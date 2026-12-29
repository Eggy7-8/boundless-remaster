#pragma once

#include "Battle.h"

struct FDayCare
{
	TOptional<FMon> Resident[2];
	int Earned[2] = {};
};
