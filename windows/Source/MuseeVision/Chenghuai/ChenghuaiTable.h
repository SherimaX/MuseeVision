#pragma once

#include "Chenghuai/ChenghuaiKit.h"

namespace ChenghuaiTable
{
	/** Install a table in plan metres. False means an unfurnished source checkout. */
	bool Install(ChenghuaiKit::FPart& Timber, const TCHAR* Room, const ChenghuaiKit::FLocal& Local,
		double U0, double U1, double V0, double V1, double Floor, double Height);
}
