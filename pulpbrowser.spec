Name: pulpbrowser
Version: 0.0.0
Release: py3
Summary: Get sosreport pulpcore files and generates user friendly html pages for tasks.

License: GPLv3
URL:            https://github.com/pafernanr/pulpbrowser
Source0: https://github.com/pafernanr/%{name}-%{version}.tar.gz
Group: Applications/System
BuildArch: noarch

BuildRoot: %{_tmppath}/%{name}-buildroot
BuildRequires:  python3-devel
BuildRequires:  python3-setuptools
Requires: python3-jinja2
Requires: python3-pytz

%description
Read sosreport dynflow files and generates user friendly html pages for Tasks.

%prep
%setup -qn %{name}-%{version}

%build

%install
rm -rf ${RPM_BUILD_ROOT}

mkdir -p ${RPM_BUILD_ROOT}/usr/lib/tools/pulpbrowser/bin
install -D -m 755 pulpbrowser/bin/__init__.py ${RPM_BUILD_ROOT}/usr/lib/tools/pulpbrowser/bin/__init__.py
cp -rp pulpbrowser ${RPM_BUILD_ROOT}/usr/lib/tools/

rm -rf ${RPM_BUILD_ROOT}/usr/lib/tools/%{name}/lib/__pycache__

%post
ln -s -f /usr/lib/tools/pulpbrowser/bin/__init__.py /usr/bin/pulpbrowser

%postun
if [ $1 -eq 0 ] ; then
    rm -f /usr/bin/%{name}
fi

%clean
rm -rf ${RPM_BUILD_ROOT}

%files
%defattr(-,root,root,-)
/usr/lib/tools/pulpbrowser
